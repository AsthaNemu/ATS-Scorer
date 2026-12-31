
import json
import logging
import re
from typing import Dict, Any, Optional, List

from groq import AsyncGroq

from backend.core.config import GROQ_API_KEY, GROQ_MODEL


logger = logging.getLogger("ats_resume_scorer")

_client = None


# ============================================================
# 1. GROQ CLIENT INITIALIZATION
# ============================================================

def _get_client() -> AsyncGroq:

    global _client

    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing from environment variables.")

    if _client is None:
        _client = AsyncGroq(api_key=GROQ_API_KEY)

    return _client


# ============================================================
# 2. CALL GROQ API
# ============================================================

async def _call_groq(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.0,
    max_tokens: int = 4096
) -> str:

    client = _get_client()

    response = await client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"}
    )

    if not response.choices:
        raise ValueError("Groq returned an empty response.")

    content = response.choices[0].message.content

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Groq returned empty response content.")

    return content.strip()


# ============================================================
# 3. JSON RESPONSE PARSING
# ============================================================

def _try_parse_json(response_text: str) -> Dict[str, Any]:

    if not isinstance(response_text, str) or not response_text.strip():
        raise ValueError("Empty JSON response received from Groq.")

    response_text = response_text.strip()

    # Remove Markdown code fences if present.
    response_text = re.sub(
        r"^```(?:json)?\s*",
        "",
        response_text,
        flags=re.IGNORECASE
    )

    response_text = re.sub(
        r"\s*```$",
        "",
        response_text
    )

    try:
        parsed_data = json.loads(response_text)

    except json.JSONDecodeError:

        # Try extracting the JSON object from surrounding text.
        start = response_text.find("{")
        end = response_text.rfind("}")

        if start == -1 or end == -1 or end <= start:
            raise ValueError("Groq response does not contain valid JSON.")

        parsed_data = json.loads(response_text[start:end + 1])

    if not isinstance(parsed_data, dict):
        raise ValueError("Groq response must be a JSON object.")

    return parsed_data


# ============================================================
# 4. RESUME RESULT VALIDATION
# ============================================================

def _validate_resume_result(data: Dict[str, Any]) -> Dict[str, Any]:

    if not isinstance(data, dict):
        data = {}

    # Personal information
    personal_fields = [
        "name",
        "email",
        "phone",
        "linkedin",
        "github",
        "professional_summary",
    ]

    for field in personal_fields:
        if not isinstance(data.get(field), str):
            data[field] = ""

    # List fields
    list_fields = [
        "skills",
        "keywords",
        "action_verbs",
        "certifications",
    ]

    for field in list_fields:

        if not isinstance(data.get(field), list):
            data[field] = []

        data[field] = [
            item.strip()
            for item in data[field]
            if isinstance(item, str) and item.strip()
        ]

    # Experience
    if not isinstance(data.get("experience"), list):
        data["experience"] = []

    validated_experience = []

    for experience in data["experience"]:

        if not isinstance(experience, dict):
            continue

        duration = experience.get("duration_months", 0)

        try:
            duration = int(duration) if duration is not None else 0
        except (ValueError, TypeError):
            duration = 0

        validated_experience.append({
            "job_title": (
                experience.get("job_title")
                if isinstance(experience.get("job_title"), str)
                else ""
            ),
            "company": (
                experience.get("company")
                if isinstance(experience.get("company"), str)
                else ""
            ),
            "duration_months": max(0, duration),
            "description": (
                experience.get("description")
                if isinstance(experience.get("description"), str)
                else ""
            ),
        })

    data["experience"] = validated_experience

    # Education
    if not isinstance(data.get("education"), list):
        data["education"] = []

    validated_education = []

    for education in data["education"]:

        if not isinstance(education, dict):
            continue

        validated_education.append({
            "degree": (
                education.get("degree")
                if isinstance(education.get("degree"), str)
                else ""
            ),
            "institution": (
                education.get("institution")
                if isinstance(education.get("institution"), str)
                else ""
            ),
            "year": (
                education.get("year")
                if isinstance(education.get("year"), str)
                else str(education.get("year") or "")
            ),
            "grade": (
                education.get("grade")
                if isinstance(education.get("grade"), str)
                else str(education.get("grade") or "")
            ),
        })

    data["education"] = validated_education

    # Projects
    if not isinstance(data.get("projects"), list):
        data["projects"] = []

    validated_projects = []

    for project in data["projects"]:

        if not isinstance(project, dict):
            continue

        technologies = project.get("technologies", [])

        if not isinstance(technologies, list):
            technologies = []

        technologies = [
            item.strip()
            for item in technologies
            if isinstance(item, str) and item.strip()
        ]

        validated_projects.append({
            "title": (
                project.get("title")
                if isinstance(project.get("title"), str)
                else ""
            ),
            "description": (
                project.get("description")
                if isinstance(project.get("description"), str)
                else ""
            ),
            "technologies": technologies,
        })

    data["projects"] = validated_projects

    return data


# ============================================================
# 5. JD RESULT VALIDATION
# ============================================================

def _validate_jd_result(data: Dict[str, Any]) -> Dict[str, Any]:

    if not isinstance(data, dict):
        data = {}

    string_fields = [
        "job_title",
        "company",
        "description",
        "requirements",
    ]

    for field in string_fields:
        if not isinstance(data.get(field), str):
            data[field] = ""

    list_fields = [
        "required_skills",
        "preferred_skills",
        "keywords",
    ]

    for field in list_fields:

        if not isinstance(data.get(field), list):
            data[field] = []

        data[field] = [
            item.strip()
            for item in data[field]
            if isinstance(item, str) and item.strip()
        ]

    return data


# ============================================================
# 6. RESUME PARSER
# ============================================================

async def parse_resume(raw_text: str) -> Dict[str, Any]:

    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("Resume text cannot be empty.")

    system_prompt = """
You are an expert resume information extraction system.

Your task is to extract structured information from the provided resume.

Return ONLY a valid JSON object.
Do not include Markdown, explanations, or text outside the JSON.

Use this exact JSON structure:

{
    "name": "",
    "email": "",
    "phone": "",
    "linkedin": "",
    "github": "",
    "professional_summary": "",
    "skills": [],
    "experience": [
        {
            "job_title": "",
            "company": "",
            "duration_months": 0,
            "description": ""
        }
    ],
    "education": [
        {
            "degree": "",
            "institution": "",
            "year": "",
            "grade": ""
        }
    ],
    "certifications": [],
    "projects": [
        {
            "title": "",
            "description": "",
            "technologies": []
        }
    ],
    "action_verbs": [],
    "keywords": []
}

IMPORTANT RULES:

1. Extract information only from the resume.
2. Never invent missing information.
3. Use empty strings or empty lists when information is unavailable.
4. Extract the complete professional summary section.
5. Extract technical and non-technical skills separately as individual strings.
6. Extract every experience entry separately.
7. Calculate duration_months as an integer when dates are available.
8. For Present or Current employment, calculate duration up to the current date.
9. If duration cannot be determined, use 0.
10. Extract project technologies as individual strings.
11. Extract certifications as individual strings.
12. Extract action verbs actually used in the resume.
13. Extract important technical and professional keywords.
14. Do not confuse education, experience, and projects.
15. Do not add skills that are not supported by the resume.
"""

    user_prompt = f"""
Extract structured information from this resume:

{raw_text}
"""

    try:

        response_text = await _call_groq(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
            max_tokens=4096
        )

        parsed_data = _try_parse_json(response_text)

        return _validate_resume_result(parsed_data)

    except Exception as exc:

        logger.exception("Resume parsing failed: %s", exc)
        raise


# ============================================================
# 7. JOB DESCRIPTION PARSER
# ============================================================

async def parse_JD(job_description: str) -> Dict[str, Any]:

    if (
        not isinstance(job_description, str)
        or not job_description.strip()
    ):
        raise ValueError("Job description cannot be empty.")

    system_prompt = """
You are an expert job description analysis system.

Your task is to extract structured information from a job description.

Return ONLY a valid JSON object.
Do not include Markdown, explanations, or text outside the JSON.

Use this exact JSON structure:

{
    "job_title": "",
    "company": "",
    "description": "",
    "requirements": "",
    "required_skills": [],
    "preferred_skills": [],
    "keywords": []
}

IMPORTANT RULES:

1. Extract information only from the supplied job description.
2. Never invent missing information.
3. Use empty strings or empty lists when information is unavailable.
4. Required skills are explicitly mandatory skills or qualifications.
5. Preferred skills are desirable but not mandatory.
6. Extract technical skills as individual strings.
7. Extract programming languages, frameworks, libraries, databases,
   tools, platforms, and relevant technologies.
8. Include important non-technical requirements when relevant.
9. Avoid duplicate keywords.
10. Do not classify a preferred skill as required unless the JD
    explicitly makes it mandatory.
11. Preserve the meaning of the original job description.
"""

    user_prompt = f"""
Analyze this job description:

{job_description}
"""

    try:

        response_text = await _call_groq(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
            max_tokens=4096
        )

        parsed_data = _try_parse_json(response_text)

        return _validate_jd_result(parsed_data)

    except Exception as exc:

        logger.exception("Job description parsing failed: %s", exc)
        raise
