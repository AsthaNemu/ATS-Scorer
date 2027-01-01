import logging

from fastapi import APIRouter, File, HTTPException, UploadFile, Depends
from fastapi.responses import StreamingResponse
from io import BytesIO
from urllib.parse import quote
from backend.services.resume_parser import (
    extract_resume_content,
    FileValidationError,
)

from backend.utils.file_utils import (
    TextExtractionError,
    log_error,
)

from backend.core.security import get_current_user

from backend.database.supabase import (
    upload_resume_file,
    save_resume,
    get_user_resumes,
    get_resume,
    download_resume_file,
    delete_resume,
)

logger = logging.getLogger("ats_resume_scorer")

router = APIRouter(
    prefix="/resume",
    tags=["Resume"]
)


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Validate a resume, extract its content,
    and save the original file in Supabase Storage.
    """

    try:
        # 1. Validate the file and extract its text
        resume_data = await extract_resume_content(file)

        # 2. Read the original file again for Storage upload
        await file.seek(0)
        file_data = await file.read()

        # 3. Get authenticated user's details
        user_id = current_user["user_id"]
        access_token = current_user["access_token"]

        # 4. Upload original resume to Supabase Storage
        storage_path = await upload_resume_file(
            user_id=user_id,
            filename=file.filename,
            file_data=file_data,
            access_token=access_token
        )

        # 5. Save resume metadata in saved_resumes table
        resume_id = await save_resume(
            user_id=user_id,
            filename=file.filename,
            storage_path=storage_path,
            access_token=access_token
        )

        # 6. Return successful response
        return {
            "success": True,
            "message": "Resume uploaded and saved successfully.",
            "data": {
                **resume_data,
                "resume_id": resume_id,
                "storage_path": storage_path
            }
        }

    except FileValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except TextExtractionError as e:
        log_error(e, context="resume_upload")

        raise HTTPException(
            status_code=422,
            detail="Unable to extract readable text from the uploaded resume."
        )

    except HTTPException:
        raise

    except Exception as e:
        log_error(e, context="resume_upload")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the resume."
        )

    finally:
        await file.close()


@router.get("/list")
async def list_saved_resumes(
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve all resumes saved by the authenticated user.
    """

    try:
        resumes = await get_user_resumes(
            user_id=current_user["user_id"],
            access_token=current_user["access_token"]
        )

        return {
            "success": True,
            "message": "Saved resumes retrieved successfully.",
            "total": len(resumes),
            "data": resumes
        }

    except Exception as e:
        log_error(e, context="resume_list")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve saved resumes."
        )

@router.get("/{resume_id}/download")
async def download_saved_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download a previously saved resume.
    """

    try:
        resume = await get_resume(
            user_id=current_user["user_id"],
            resume_id=resume_id,
            access_token=current_user["access_token"]
        )

        if not resume:
            raise HTTPException(
                status_code=404,
                detail="Resume not found."
            )

        file_data = await download_resume_file(
            storage_path=resume["storage_path"],
            access_token=current_user["access_token"]
        )

        filename = resume["filename"]

        content_type = (
            "application/pdf"
            if filename.lower().endswith(".pdf")
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )

        return StreamingResponse(
            BytesIO(file_data),
            media_type=content_type,
            headers={
                "Content-Disposition":
                    f"attachment; filename*=UTF-8''{quote(filename)}"
            }
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.exception("Failed to download saved resume")

        raise HTTPException(
            status_code=500,
            detail="Unable to download saved resume."
        )

@router.delete("/{resume_id}")
async def delete_saved_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Delete a saved resume from Supabase Storage
    and remove its metadata from the database.
    """

    try:
        deleted = await delete_resume(
            user_id=current_user["user_id"],
            resume_id=resume_id,
            access_token=current_user["access_token"]
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Resume not found."
            )

        return {
            "success": True,
            "message": "Resume deleted successfully.",
            "resume_id": resume_id
        }

    except HTTPException:
        raise

    except Exception as e:
        logger.exception("Failed to delete saved resume")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete saved resume."
        )