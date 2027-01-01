import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.core.security import get_current_user
from backend.database.supabase import (
    delete_job_description,
    get_user_job_descriptions,
    save_job_description,
)
from backend.services.groq_parser import parse_JD
from backend.utils.file_utils import log_error

logger=logging.getLogger("ats_resume_scorer")

router=APIRouter(
    prefix="/jd",
    tags=["Job Description"]
)
class JDRequest(BaseModel):
    job_description:str=Field(
        ...,
        min_length=1,
        description="Raw job description text"
    )

@router.post("/analyze")
async def analyze_jd(
    request:JDRequest,
    current_user: dict = Depends(get_current_user)
):
    """
      Parse a job description and extract structured information.
    """
    try:
        jd_data=await parse_JD(request.job_description)
        return{
            "success":True,
            "message":"Job description analyzed successfully.",
            "data":jd_data
        }
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
    except Exception as e:
        log_error(e,context="jd_analysis")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while analyzing the job description."
        )


class SaveJDRequest(BaseModel):
    job_title: str = Field(..., min_length=1, max_length=200)
    company: Optional[str] = Field(None, max_length=200)
    description: str = Field(..., min_length=1)


@router.post("/save")
async def save_jd(
    request: SaveJDRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Save a job description so it can be reused through job_description_id.
    """
    job_title = request.job_title.strip()
    description = request.description.strip()

    if not job_title or not description:
        raise HTTPException(
            status_code=400,
            detail="Job title and description cannot be empty."
        )

    try:
        jd_id = await save_job_description(
            user_id=current_user["user_id"],
            jd_data={
                "job_title": job_title,
                "company": (request.company or "").strip() or None,
                "description": description,
            },
            access_token=current_user["access_token"]
        )
    except Exception as e:
        log_error(e, context="jd_save")
        jd_id = None

    if not jd_id:
        raise HTTPException(
            status_code=500,
            detail="Unable to save the job description."
        )

    return {
        "success": True,
        "message": "Job description saved successfully.",
        "job_description_id": jd_id
    }


@router.get("/list")
async def list_jds(current_user: dict = Depends(get_current_user)):
    """
    Retrieve all job descriptions saved by the authenticated user.
    """
    try:
        job_descriptions = await get_user_job_descriptions(
            user_id=current_user["user_id"],
            access_token=current_user["access_token"]
        )
    except Exception as e:
        log_error(e, context="jd_list")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve saved job descriptions."
        )

    return {
        "success": True,
        "total": len(job_descriptions),
        "data": job_descriptions
    }


@router.delete("/{job_description_id}")
async def delete_jd(
    job_description_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        deleted = await delete_job_description(
            user_id=current_user["user_id"],
            job_description_id=job_description_id,
            access_token=current_user["access_token"]
        )
    except Exception as e:
        log_error(e, context="jd_delete")
        raise HTTPException(
            status_code=500,
            detail="Unable to delete the job description."
        )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Job description not found."
        )

    return {
        "success": True,
        "message": "Job description deleted successfully.",
        "job_description_id": job_description_id
    }
