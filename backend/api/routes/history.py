
import logging

from fastapi import APIRouter, Depends, HTTPException

from backend.core.security import get_current_user
from io import BytesIO
from fastapi.responses import StreamingResponse

from backend.services.pdf_export import PDFUnavailableError, generate_pdf_report

from backend.database.supabase import (
    get_user_history,
    get_analysis,
    delete_analysis,
)


logger = logging.getLogger("ats_resume_scorer")


router = APIRouter(
    prefix="/history",
    tags=["History"]
)


# GET ALL ANALYSES
@router.get("/list")
async def list_analysis(
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]
        access_token = current_user["access_token"]

        history = await get_user_history(
            user_id=user_id,
            access_token=access_token
        )

        return {
            "message": "Analysis history retrieved successfully.",
            "total": len(history),
            "history": history
        }

    except Exception as exc:
        logger.exception("Error retrieving analysis history: %s", exc)
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve analysis history."
        )


# GET ONE ANALYSIS
@router.get("/{analysis_id}")
async def get_analysis_details(
    analysis_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        access_token = current_user["access_token"]

        analysis = await get_analysis(
            user_id=current_user["user_id"],
            analysis_id=analysis_id,
            access_token=access_token
        )

        if not analysis:
            raise HTTPException(
                status_code=404,
                detail="Analysis not found."
            )

        return {
            "message": "Analysis retrieved successfully.",
            "analysis": analysis
        }

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("Error retrieving analysis: %s", exc)
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve analysis."
        )


# DELETE ONE ANALYSIS
@router.delete("/{analysis_id}")
async def remove_analysis(
    analysis_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        user_id = current_user["user_id"]
        access_token = current_user["access_token"]

        deleted = await delete_analysis(
            user_id=user_id,
            analysis_id=analysis_id,
            access_token=access_token
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Analysis not found or could not be deleted."
            )

        return {
            "message": "Analysis deleted successfully.",
            "analysis_id": analysis_id
        }

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("Error deleting analysis: %s", exc)
        raise HTTPException(
            status_code=500,
            detail="Unable to delete analysis."
        )



# DOWNLOAD ANALYSIS AS PDF
@router.get("/{analysis_id}/report")
async def download_analysis_report(
    analysis_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        access_token = current_user["access_token"]

        # Retrieve saved analysis
        analysis = await get_analysis(
            user_id=current_user["user_id"],
            analysis_id=analysis_id,
            access_token=access_token
        )

        if not analysis:
            raise HTTPException(
                status_code=404,
                detail="Analysis not found."
            )

        # Extract the actual analysis result
        analysis_data = analysis.get("analysis_result")

        if not analysis_data:
            raise HTTPException(
                status_code=404,
                detail="Analysis result not available."
            )

        # Generate combined PDF
        pdf_bytes = generate_pdf_report(analysis_data)

        # Return downloadable PDF
        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="ATS_Report_{analysis_id}.pdf"'
            }
        )

    except PDFUnavailableError as exc:
        logger.error("%s Cause: %s", exc, exc.__cause__)
        raise HTTPException(status_code=503, detail=str(exc))

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception(
            "Error downloading analysis report: %s",
            exc
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate PDF report."
        )
