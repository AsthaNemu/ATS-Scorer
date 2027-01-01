import asyncio
import json
import logging

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.core.security import get_current_user

from backend.database.supabase import (
    get_resume,
    download_resume_file,
    get_job_description,
    save_job_description,
    save_analysis,
)

from backend.services.resume_parser import extract_text
from backend.orchestration.resume_analyzer import (
    ProgressCallback,
    analyze_full_resume,
    ignore_progress,
)


# --------------------------------------------------
# LOGGER
# --------------------------------------------------

logger = logging.getLogger("ats_resume_scorer")


# --------------------------------------------------
# ROUTER
# --------------------------------------------------

router = APIRouter(
    prefix="/analysis",
    tags=["Analysis"]
)


# --------------------------------------------------
# ANALYSIS REQUEST MODEL
# --------------------------------------------------

class AnalysisRequest(BaseModel):

    resume_id: str = Field(..., min_length=1)

    job_description_id: Optional[str] = None

    job_description: Optional[str] = None
    job_title: Optional[str] = None
    company: Optional[str] = None


# --------------------------------------------------
# RUN RESUME ANALYSIS
# --------------------------------------------------

@router.post("/run")
async def run_analysis(
    data: AnalysisRequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    return await _perform_analysis(data, request, current_user)


@router.post("/run/stream")
async def run_analysis_with_progress(
    data: AnalysisRequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Same as /run, but streams one JSON object per line while it works:

        {"type": "progress", "step": "...", "detail": "..."}
        {"type": "result", ...}  or  {"type": "error", "detail": "..."}

    Errors arrive in the stream because the 200 status is already sent.
    """

    events: asyncio.Queue = asyncio.Queue()

    def on_progress(step: str, detail: str) -> None:
        events.put_nowait(
            {"type": "progress", "step": step, "detail": detail}
        )

    async def work():
        try:
            result = await _perform_analysis(
                data, request, current_user, on_progress
            )
            events.put_nowait({"type": "result", **jsonable_encoder(result)})
        except HTTPException as exc:
            events.put_nowait({"type": "error", "detail": exc.detail})

    async def stream():
        task = asyncio.create_task(work())
        try:
            while True:
                event = await events.get()
                yield json.dumps(event) + "\n"
                if event["type"] != "progress":
                    break
        finally:
            # Stops the work if the client cancelled.
            task.cancel()

    return StreamingResponse(stream(), media_type="application/x-ndjson")


async def _perform_analysis(
    data: AnalysisRequest,
    request: Request,
    current_user: dict,
    on_progress: ProgressCallback = ignore_progress
) -> dict:

    try:

        # STEP 1: Get authenticated user's information

        user_id = current_user["user_id"]
        access_token = current_user["access_token"]


        # STEP 2: Validate Job Description input

        if data.job_description_id and data.job_description:
            raise HTTPException(
                status_code=400,
                detail="Provide either a saved job description ID or a new job description, not both."
            )

        raw_job_description = (
            data.job_description.strip()
            if data.job_description
            else None
        )

        if data.job_description is not None and not raw_job_description:
            raise HTTPException(
                status_code=400,
                detail="Job description cannot be empty."
            )

        if raw_job_description:

            if not data.job_title or not data.job_title.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Job title is required for a new job description."
                )

            if not data.company or not data.company.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Company name is required for a new job description."
                )


        # STEP 3: Retrieve saved resume metadata

        resume = await get_resume(
            user_id=user_id,
            resume_id=data.resume_id,
            access_token=access_token
        )

        if not resume:
            raise HTTPException(
                status_code=404,
                detail="Resume not found."
            )


        # STEP 4: Get resume storage information

        filename = resume.get("filename")
        storage_path = resume.get("storage_path")

        if not filename or not storage_path:
            raise HTTPException(
                status_code=400,
                detail="Resume information is incomplete."
            )

        file_extension = filename.rsplit(".", 1)[-1].lower()

        if file_extension not in ["pdf", "docx"]:
            raise HTTPException(
                status_code=400,
                detail="Only PDF and DOCX resumes are supported."
            )


        # STEP 5: Download original resume file

        file_data = await download_resume_file(
            storage_path=storage_path,
            access_token=access_token
        )


        # STEP 6: Extract text from resume

        resume_text = extract_text(
            file_data=file_data,
            file_type=file_extension
        )

        if not resume_text or not resume_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the resume."
            )


        on_progress("read", f"Read {len(resume_text.split()):,} words")


        # STEP 7: Retrieve or save Job Description

        job_description = None
        job_description_id = None

        if data.job_description_id:

            # Retrieve existing saved JD

            saved_jd = await get_job_description(
                user_id=user_id,
                job_description_id=data.job_description_id,
                access_token=access_token
            )

            if not saved_jd:
                raise HTTPException(
                    status_code=404,
                    detail="Job description not found."
                )

            job_description = saved_jd.get("description")

            if not job_description or not job_description.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Saved job description has no readable description."
                )

            job_description_id = data.job_description_id

        elif raw_job_description:

            # Save new JD

            jd_data = {
                "job_title": data.job_title.strip(),
                "company": data.company.strip(),
                "description": raw_job_description,
                "requirements": [],
                "required_skills": [],
                "preferred_skills": [],
                "keywords": []
            }

            job_description_id = await save_job_description(
                user_id=user_id,
                jd_data=jd_data,
                access_token=access_token
            )

            if not job_description_id:
                raise HTTPException(
                    status_code=500,
                    detail="Could not save the job description."
                )

            job_description = raw_job_description


        # STEP 8: Get NLP models from application state

        nlp = getattr(request.app.state, "nlp", None)
        embedder = getattr(request.app.state, "embedder", None)

        if nlp is None or embedder is None:
            raise HTTPException(
                status_code=500,
                detail="NLP models are not loaded."
            )


        # STEP 9: Perform complete resume analysis

        analysis_result = await analyze_full_resume(
            resume_text=resume_text,
            nlp=nlp,
            embedder=embedder,
            job_description=job_description,
            on_progress=on_progress
        )


        # STEP 10: Save analysis result in Supabase

        analysis_id = await save_analysis(
            user_id=user_id,
            filename=filename,
            analysis_result=analysis_result,
            access_token=access_token,
            resume_id=data.resume_id,
            job_description_id=job_description_id
        )

        if not analysis_id:
            raise HTTPException(
                status_code=500,
                detail="Analysis completed but could not be saved."
            )


        on_progress("save", "Saved to your history")


        # STEP 11: Return response to frontend

        logger.info(
            "Resume analysis completed successfully for user %s",
            user_id
        )

        return {
            "message": "Resume analysis completed successfully.",
            "analysis_id": analysis_id,
            "resume_id": data.resume_id,
            "job_description_id": job_description_id,
            "filename": filename,
            "analysis": analysis_result
        }


    except HTTPException:
        raise

    except Exception as exc:

        logger.exception(
            "Error while performing resume analysis: %s",
            exc
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while analyzing the resume."
        )
