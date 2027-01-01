
import logging
import httpx
import json
import uuid

from datetime import datetime, timezone
from typing import List, Optional, Dict
from urllib.parse import quote

from backend.core.config import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

from backend.core.http import SSL_CONTEXT

logger = logging.getLogger("ats_resume_scorer")

STORAGE_BUCKET = "resumes"
MAX_FILE_SIZE = 5 * 1024 * 1024


# --------------------------------------------------
# SUPABASE HEADERS
# --------------------------------------------------

def _get_headers(access_token: Optional[str] = None):

    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        return None

    headers = {
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }

    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    return headers


# --------------------------------------------------
# SUPABASE STORAGE URL
# --------------------------------------------------

def _get_storage_url(storage_path: str) -> str:

    encoded_path = quote(storage_path, safe="/")

    return (
        f"{SUPABASE_URL.rstrip('/')}"
        f"/storage/v1/object/{STORAGE_BUCKET}/{encoded_path}"
    )


# --------------------------------------------------
# GENERIC SUPABASE DATABASE REQUEST
# --------------------------------------------------

async def _supabase_request(
    method: str,
    table: str,
    access_token: Optional[str] = None,
    params: Optional[Dict] = None,
    payload: Optional[Dict] = None
):

    headers = _get_headers(access_token)

    if headers is None:
        raise ValueError("Supabase configuration is missing")

    url = f"{SUPABASE_URL.rstrip('/')}/rest/v1/{table}"

    try:

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=payload
            )

            response.raise_for_status()

            if response.status_code == 204 or not response.content:
                return None

            return response.json()

    except httpx.HTTPStatusError as e:

        logger.error(f"Supabase HTTP error: {e.response.text}")
        raise

    except httpx.RequestError as e:

        logger.error(f"Supabase connection error: {e}")
        raise


# --------------------------------------------------
# SAVE ANALYSIS
# --------------------------------------------------


async def save_analysis(
    user_id: str,
    filename: str,
    analysis_result: Dict,
    access_token: str,
    resume_id: Optional[str] = None,
    job_description_id: Optional[str] = None
) -> Optional[str]:

    headers = _get_headers(access_token)

    if not headers:
        raise ValueError("Supabase configuration is missing")

    # Convert nested objects into JSON-compatible data
    def _json_default(o):

        if hasattr(o, "model_dump"):
            return o.model_dump(mode="json")

        return str(o)

    serializable_result = json.loads(
        json.dumps(analysis_result, default=_json_default)
    )

    # Extract JD matching information
    jd_analysis = serializable_result.get("jd_match_analysis") or {}

    # Prepare database document
    doc = {
        "user_id": user_id,
        "filename": filename,
        "resume_id": resume_id,
        "job_description_id": job_description_id,
        "ats_score": serializable_result.get("ats_score", 0),
        "keyword_match": serializable_result.get("keyword_match", 0),
        "missing_keywords": jd_analysis.get("missing_keywords", []),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "analysis_result": serializable_result
    }

    try:

        data = await _supabase_request(
            method="POST",
            table="analyses",
            access_token=access_token,
            payload=doc
        )

        if data and len(data) > 0:

            inserted_id = data[0].get("id")

            if inserted_id:

                logger.info(
                    f"Saved analysis for user {user_id}: {inserted_id}"
                )

                return str(inserted_id)

        return None

    except Exception as exc:

        logger.error(f"Failed to save analysis: {exc}")
        raise

# --------------------------------------------------
# GET SINGLE ANALYSIS
# --------------------------------------------------

async def get_analysis(
    user_id: str,
    analysis_id: str,
    access_token: str
) -> Optional[Dict]:

    try:

        result = await _supabase_request(
            method="GET",
            table="analyses",
            access_token=access_token,
            params={
                "id": f"eq.{analysis_id}",
                "user_id": f"eq.{user_id}",
                "select": "*"
            }
        )

        if result and len(result) > 0:
            return result[0]

        return None

    except Exception as exc:

        logger.error(f"Failed to retrieve analysis: {exc}")
        raise


# --------------------------------------------------
# GET USER ANALYSIS HISTORY
# --------------------------------------------------


# --------------------------------------------------
# GET USER ANALYSIS HISTORY
# --------------------------------------------------

async def get_user_history(
    user_id: str,
    access_token: str
) -> List[Dict]:

    try:

        docs = await _supabase_request(
            method="GET",
            table="analyses",
            access_token=access_token,
            params={
                "user_id": f"eq.{user_id}",
                "select": (
                    "id, filename, ats_score, keyword_match, "
                    "missing_keywords, created_at, resume_id, "
                    "job_description_id, "
                    "saved_resumes(filename), "
                    "job_descriptions(job_title, company, description, requirements, required_skills, preferred_skills)"
                ),
                "order": "created_at.desc"
            }
        )

        results = []

        for doc in docs or []:

            resume_data = doc.get("saved_resumes") or {}
            jd_data = doc.get("job_descriptions") or {}

            results.append({
                "id": str(doc.get("id")),
                "filename": doc.get("filename", "resume"),
                "resume_name": resume_data.get(
                    "filename",
                    doc.get("filename", "resume")
                ),
                "resume_id": doc.get("resume_id"),
                "job_description_id": doc.get("job_description_id"),
                "job_title": jd_data.get(
                    "job_title",
                    "Not specified"
                ),
                "company": jd_data.get(
                    "company",
                    "Not specified"
                ),
                "ats_score": doc.get("ats_score", 0),
                "keyword_match": doc.get("keyword_match", 0),
                "missing_keywords": doc.get("missing_keywords", []),
                "date": doc.get("created_at", ""),
                "created_at": doc.get("created_at", "")
            })

        return results

    except Exception as exc:

        logger.error(
            f"Failed to retrieve analysis history for user {user_id}: {exc}"
        )

        raise

# --------------------------------------------------
# DELETE ANALYSIS
# --------------------------------------------------

async def delete_analysis(
    user_id: str,
    analysis_id: str,
    access_token: str
) -> bool:

    # Supabase returns the deleted rows, so an empty list means no match.
    deleted_rows = await _supabase_request(
        method="DELETE",
        table="analyses",
        access_token=access_token,
        params={
            "id": f"eq.{analysis_id}",
            "user_id": f"eq.{user_id}"
        }
    )

    return bool(deleted_rows)


# --------------------------------------------------
# UPLOAD RESUME FILE TO SUPABASE STORAGE
# --------------------------------------------------

async def upload_resume_file(
    user_id: str,
    filename: str,
    file_data: bytes,
    access_token: str
) -> str:

    headers = _get_headers(access_token)

    if not headers:
        raise ValueError("Supabase configuration is missing")

    # Validate empty file
    if not file_data:
        raise ValueError("Resume file is empty.")

    # Validate file size
    if len(file_data) > MAX_FILE_SIZE:
        raise ValueError("Resume file exceeds the 5 MB limit.")

    # Validate file extension and MIME type
    if filename.lower().endswith(".pdf"):

        content_type = "application/pdf"

    elif filename.lower().endswith(".docx"):

        content_type = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )

    else:

        raise ValueError("Only PDF and DOCX files are supported.")

    # Generate a unique filename to prevent overwriting
    file_extension = filename.rsplit(".", 1)[-1].lower()

    unique_filename = f"{uuid.uuid4()}.{file_extension}"

    # Organize files inside the user's folder
    storage_path = f"{user_id}/{unique_filename}"

    headers["Content-Type"] = content_type

    url = _get_storage_url(storage_path)

    try:

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers,
                content=file_data
            )

            response.raise_for_status()

        logger.info(
            f"Resume uploaded successfully: {storage_path}"
        )

        return storage_path

    except httpx.HTTPStatusError as exc:

        logger.error(
            f"Resume upload HTTP error: {exc.response.text}"
        )

        raise

    except httpx.RequestError as exc:

        logger.error(
            f"Resume upload connection error: {exc}"
        )

        raise

# --------------------------------------------------
# SAVE RESUME METADATA IN DATABASE
# --------------------------------------------------

async def save_resume(
    user_id: str,
    filename: str,
    storage_path: str,
    access_token: str
) -> Optional[str]:

    doc = {
        "user_id": user_id,
        "filename": filename,
        "storage_path": storage_path,
        "uploaded_at": datetime.now(timezone.utc).isoformat()
    }

    try:

        data = await _supabase_request(
            method="POST",
            table="saved_resumes",
            access_token=access_token,
            payload=doc
        )

        if data and len(data) > 0:

            resume_id = data[0].get("id")

            if resume_id:

                logger.info(
                    f"Resume metadata saved for user {user_id}: {resume_id}"
                )

                return str(resume_id)

        return None

    except Exception as exc:

        logger.error(f"Failed to save resume metadata: {exc}")
        raise


# --------------------------------------------------
# GET ALL RESUMES OF A USER
# --------------------------------------------------

async def get_user_resumes(
    user_id: str,
    access_token: str
) -> List[Dict]:

    try:
        data = await _supabase_request(
            method="GET",
            table="saved_resumes",
            access_token=access_token,
            params={
                "user_id": f"eq.{user_id}",
                "select": "id, filename, storage_path, uploaded_at",
                "order": "uploaded_at.desc"
            }
        )

        return data or []

    except Exception as exc:
        logger.error(f"Failed to retrieve user resumes: {exc}")
        raise


# --------------------------------------------------
# GET ONE RESUME BY ID
# --------------------------------------------------

async def get_resume(
    user_id: str,
    resume_id: str,
    access_token: str
) -> Optional[Dict]:

    try:
        data = await _supabase_request(
            method="GET",
            table="saved_resumes",
            access_token=access_token,
            params={
                "id": f"eq.{resume_id}",
                "user_id": f"eq.{user_id}",
                "select": "*"
            }
        )

        if data and len(data) > 0:
            return data[0]

        return None

    except Exception as exc:
        logger.error(f"Failed to retrieve resume: {exc}")
        raise


# --------------------------------------------------
# DOWNLOAD RESUME FILE FROM SUPABASE STORAGE
# --------------------------------------------------

async def download_resume_file(
    storage_path: str,
    access_token: str
) -> bytes:

    headers = _get_headers(access_token)

    if not headers:
        raise ValueError("Supabase configuration is missing")

    url = _get_storage_url(storage_path)

    try:
        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            response = await client.get(
                url=url,
                headers=headers
            )

            response.raise_for_status()

            return response.content

    except httpx.HTTPStatusError as exc:
        logger.error(
            f"Resume download HTTP error: {exc.response.text}"
        )
        raise

    except httpx.RequestError as exc:
        logger.error(f"Resume download connection error: {exc}")
        raise


# --------------------------------------------------
# DELETE SAVED RESUME
# --------------------------------------------------


async def delete_resume(
    user_id: str,
    resume_id: str,
    access_token: str
) -> bool:

    # 1. Retrieve resume metadata
    resume = await get_resume(
        user_id=user_id,
        resume_id=resume_id,
        access_token=access_token
    )

    if not resume:
        return False

    storage_path = resume.get("storage_path")

    if not storage_path:
        raise ValueError("Resume storage path is missing.")

    # 2. Create Storage-specific headers
    # Do not include Content-Type because DELETE has no JSON body.
    headers = {
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "Authorization": f"Bearer {access_token}"
    }

    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise ValueError("Supabase configuration is missing.")

    storage_url = _get_storage_url(storage_path)

    try:
        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            # 3. Delete original file from Storage
            response = await client.delete(
                url=storage_url,
                headers=headers
            )

            if response.is_error:
                logger.error(
                    "Supabase Storage deletion failed. "
                    "Status: %s, Response: %s",
                    response.status_code,
                    response.text
                )

            response.raise_for_status()

        # 4. Delete metadata from database
        await _supabase_request(
            method="DELETE",
            table="saved_resumes",
            access_token=access_token,
            params={
                "id": f"eq.{resume_id}",
                "user_id": f"eq.{user_id}"
            }
        )

        logger.info(
            "Resume deleted successfully: %s",
            resume_id
        )

        return True

    except httpx.HTTPStatusError as exc:
        logger.error(
            "HTTP error while deleting resume: %s",
            exc.response.text
        )
        raise

    except Exception as exc:
        logger.exception(
            "Failed to delete resume: %s",
            exc
        )
        raise


# --------------------------------------------------
# SAVE JOB DESCRIPTION
# --------------------------------------------------

async def save_job_description(
    user_id: str,
    jd_data: Dict,
    access_token: str
) -> Optional[str]:

    if not jd_data:
        raise ValueError("Job description data cannot be empty.")

    # Prepare job description data for database
    doc = {
        "user_id": user_id,
        "job_title": jd_data.get("job_title"),
        "company": jd_data.get("company"),
        "description": jd_data.get("description", ""),
        "requirements": jd_data.get("requirements", ""),
        "required_skills": jd_data.get("required_skills", []),
        "preferred_skills": jd_data.get("preferred_skills", []),
        "keywords": jd_data.get("keywords", []),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    try:

        data = await _supabase_request(
            method="POST",
            table="job_descriptions",
            access_token=access_token,
            payload=doc
        )

        if data and len(data) > 0:

            jd_id = data[0].get("id")

            if jd_id:

                logger.info(
                    f"Job description saved for user {user_id}: {jd_id}"
                )

                return str(jd_id)

        return None

    except Exception as exc:

        logger.error(f"Failed to save job description: {exc}")
        raise


# --------------------------------------------------
# GET ALL JOB DESCRIPTIONS OF A USER
# --------------------------------------------------

async def get_user_job_descriptions(
    user_id: str,
    access_token: str
) -> List[Dict]:

    try:

        data = await _supabase_request(
            method="GET",
            table="job_descriptions",
            access_token=access_token,
            params={
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "created_at.desc"
            }
        )

        return data or []

    except Exception as exc:

        logger.error(
            f"Failed to retrieve job descriptions for user {user_id}: {exc}"
        )

        raise


# --------------------------------------------------
# GET ONE JOB DESCRIPTION BY ID
# --------------------------------------------------

async def get_job_description(
    user_id: str,
    job_description_id: str,
    access_token: str
) -> Optional[Dict]:

    try:

        data = await _supabase_request(
            method="GET",
            table="job_descriptions",
            access_token=access_token,
            params={
                "id": f"eq.{job_description_id}",
                "user_id": f"eq.{user_id}",
                "select": "*"
            }
        )

        if data and len(data) > 0:
            return data[0]

        return None

    except Exception as exc:

        logger.error(
            f"Failed to retrieve job description {job_description_id}: {exc}"
        )

        raise


# --------------------------------------------------
# DELETE JOB DESCRIPTION
# --------------------------------------------------

async def delete_job_description(
    user_id: str,
    job_description_id: str,
    access_token: str
) -> bool:

    deleted_rows = await _supabase_request(
        method="DELETE",
        table="job_descriptions",
        access_token=access_token,
        params={
            "id": f"eq.{job_description_id}",
            "user_id": f"eq.{user_id}"
        }
    )

    return bool(deleted_rows)
