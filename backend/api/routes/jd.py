import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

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
async def analyze_jd(request:JDRequest):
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
            detail="An uexpected error while analyzing the job description."
        )
