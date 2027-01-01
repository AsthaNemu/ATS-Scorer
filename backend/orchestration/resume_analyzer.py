
import asyncio
import logging
import spacy

from sentence_transformers import SentenceTransformer
from typing import Callable, Dict, List, Optional

from backend.schemas.schemas.schemas import IssueDetail

from backend.services.groq_parser import parse_resume, parse_JD
from backend.services.jd_matcher import compare_with_jd
from backend.services.feedback_engine import (
    analyze_issues,
    generate_overall_feedback,
)
from backend.services.ats_scoring import (
    calculate_overall_score,
    validate_skills_with_projects,
)

from backend.utils.file_utils import (
    get_default_grammar_results,
    get_default_location_results,
)


logger = logging.getLogger("ats_resume_scorer")

# Called with (step, detail) each time a step of the analysis finishes.
ProgressCallback = Callable[[str, str], None]


def ignore_progress(step: str, detail: str) -> None:
    pass


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"


async def analyze_full_resume(
    resume_text: str,
    nlp: spacy.Language,
    embedder: SentenceTransformer,
    job_description: Optional[str] = None,
    on_progress: ProgressCallback = ignore_progress,
) -> Dict:

    # --------------------------------------------------
    # STEP 1: PARSE RESUME USING GROQ
    # --------------------------------------------------

    parsed_resume = await parse_resume(resume_text)

    professional_summary = parsed_resume.get(
        "professional_summary", ""
    )

    logger.info(
        f"Groq parsed summary: {professional_summary[:100]!r}"
    )

    logger.info(
        f"Groq parsed skills count: "
        f"{len(parsed_resume.get('skills', []))}"
    )

    logger.info(
        f"Groq parsed experience count: "
        f"{len(parsed_resume.get('experience', []))}"
    )

    # --------------------------------------------------
    # STEP 2: EXTRACT STRUCTURED RESUME INFORMATION
    # --------------------------------------------------

    skills = parsed_resume.get("skills", [])
    projects = parsed_resume.get("projects", [])
    keywords = parsed_resume.get("keywords", [])
    action_verbs = parsed_resume.get("action_verbs", [])

    experience = parsed_resume.get("experience", [])

    on_progress(
        "parse",
        f"Found {_count(len(skills), 'skill')}, "
        f"{_count(len(experience), 'job')} and "
        f"{_count(len(projects), 'project')}"
    )

    # Calculate total experience duration
    experience_months = sum(
        int(entry.get("duration_months", 0) or 0)
        for entry in experience
        if isinstance(entry, dict)
    )

    contact_info = {
        "email": parsed_resume.get("email"),
        "phone": parsed_resume.get("phone"),
        "linkedin": parsed_resume.get("linkedin"),
        "github": parsed_resume.get("github"),
        "portfolio": None,
    }

    # --------------------------------------------------
    # STEP 3: VALIDATE SKILLS USING PROJECT AND EXPERIENCE
    # --------------------------------------------------

    # The embedding model blocks, so it runs in a thread to keep the
    # server responsive and let progress updates through.
    skill_validation = await asyncio.to_thread(
        validate_skills_with_projects,
        skills=skills,
        projects=projects,
        experience_entries=experience,
        embedder=embedder,
        professional_summary=professional_summary,
    )

    on_progress(
        "evidence",
        f"{len(skill_validation.get('validated_skills', []))} of "
        f"{_count(len(skills), 'skill')} backed up by a project or job"
    )

    # --------------------------------------------------
    # STEP 4: PARSE AND COMPARE JOB DESCRIPTION
    # --------------------------------------------------

    jd_comparison_result = None
    jd_keywords = None

    if job_description and job_description.strip():

        parsed_jd = await parse_JD(job_description.strip())

        jd_keywords = list(
            dict.fromkeys(
                parsed_jd.get("keywords", [])
                + parsed_jd.get("required_skills", [])
                + parsed_jd.get("preferred_skills", [])
            )
        )

        jd_comparison_result = await asyncio.to_thread(
            compare_with_jd,
            resume_data=parsed_resume,
            jd_data=parsed_jd,
            embedder=embedder,
        )

        matched = len(jd_comparison_result.get("matched_keywords", []))
        missing = len(jd_comparison_result.get("missing_keywords", []))
        on_progress(
            "job",
            f"Matched {matched} of {_count(matched + missing, 'keyword')}"
        )

    # --------------------------------------------------
    # STEP 5: GET DEFAULT GRAMMAR AND LOCATION RESULTS
    # --------------------------------------------------

    grammar_results = get_default_grammar_results()
    location_results = get_default_location_results()

    # --------------------------------------------------
    # STEP 6: CALCULATE ATS SCORE
    # --------------------------------------------------

    scores = calculate_overall_score(
        text=resume_text,
        parsed_resume=parsed_resume,
        skills=skills,
        keywords=keywords,
        action_verbs=action_verbs,
        skill_validation_results=skill_validation,
        grammar_results=grammar_results,
        location_results=location_results,
        jd_keywords=jd_keywords,
        experience_months=experience_months,
        jd_analysis=jd_comparison_result,
    )

    # --------------------------------------------------
    # STEP 7: ANALYZE RESUME ISSUES
    # --------------------------------------------------

    detailed_feedback = analyze_issues(
        resume_text=resume_text,
        parsed_resume=parsed_resume,
        skills=skills,
        projects=projects,
        action_verbs=action_verbs,
        skill_validation=skill_validation,
        scores=scores,
        contact_info=contact_info,
    )

    # --------------------------------------------------
    # STEP 8: GENERATE RESUME STRENGTHS
    # --------------------------------------------------

    strengths = _generate_strengths(
        parsed_resume=parsed_resume,
        skills=skills,
        projects=projects,
        action_verbs=action_verbs,
        skill_validation=skill_validation,
        scores=scores,
    )

    # --------------------------------------------------
    # STEP 9: GENERATE OVERALL FEEDBACK
    # --------------------------------------------------

    critical_issues = []

    for issue in detailed_feedback:

        if isinstance(issue, dict):
            severity = issue.get("severity_level")
            issue_title = issue.get("issue_title", "")
        else:
            severity = getattr(issue, "severity_level", None)
            issue_title = getattr(issue, "issue_title", "")

        if severity == "critical":
            critical_issues.append(issue_title)

    issues_summary = generate_overall_feedback(
        overall_score=scores["overall_score"],
        score_interpretation=scores.get(
            "overall_interpretation", ""
        ),
        strengths=strengths,
        critical_issues=critical_issues,
        detected_issues=detailed_feedback,
    )

    on_progress(
        "score",
        f"Scored the resume and found "
        f"{_count(len(detailed_feedback), 'thing')} to fix"
    )

    # --------------------------------------------------
    # STEP 10: PREPARE SKILL VALIDATION DETAILS
    # --------------------------------------------------

    validated_raw = skill_validation.get(
        "validated_skills", []
    )

    unvalidated_raw = skill_validation.get(
        "unvalidated_skills", []
    )

    skill_validation_details = {
        "validated": [
            {
                "skill": item.get("skill", ""),
                "evidence": item.get("evidence", []),
                "similarity": item.get("similarity", 0.0),
            }
            for item in validated_raw
            if isinstance(item, dict)
        ],

        "unvalidated": [
            {
                "skill": item.get("skill", ""),
                "mentioned_in": item.get("mentioned_in", []),
                "reason": item.get("reason", ""),
                "recommendation": item.get("recommendation", ""),
            }
            for item in unvalidated_raw
            if isinstance(item, dict)
        ],

        "summary_mentioned": skill_validation.get(
            "summary_mentioned_skills", []
        ),

        "total": skill_validation.get(
            "total_skills",
            len(validated_raw) + len(unvalidated_raw)
        ),

        "validated_count": skill_validation.get(
            "validated_count",
            len(validated_raw)
        ),

        "unvalidated_count": skill_validation.get(
            "unvalidated_count",
            len(unvalidated_raw)
        ),

        "validation_pct": skill_validation.get(
            "validation_percentage", 0.0
        ),
    }

    # --------------------------------------------------
    # STEP 11: PREPARE JD MATCHING INFORMATION
    # --------------------------------------------------

    matched_keywords = (
        jd_comparison_result.get("matched_keywords", [])
        if jd_comparison_result
        else list(keywords[:20])
    )

    missing_keywords = (
        jd_comparison_result.get("missing_keywords", [])
        if jd_comparison_result
        else []
    )

    # --------------------------------------------------
    # STEP 12: RETURN FINAL ANALYSIS RESPONSE
    # --------------------------------------------------

    return {
        "ats_score": scores["overall_score"],

        "component_scores": {
            "formatting": scores["formatting_score"],
            "keywords": scores["keywords_score"],
            "content": scores["content_score"],
            "ats_compatibility": scores["ats_compatibility_score"],
            "skill_validation": scores["skill_validation_score"],
        },

        "issues_summary": issues_summary,

        "detailed_feedback": detailed_feedback,

        "jd_match_analysis": jd_comparison_result,

        "skills": skills,

        "matched_keywords": matched_keywords,

        "missing_keywords": missing_keywords,

        "strengths": strengths,

        "interpretation": scores.get(
            "overall_interpretation", ""
        ),

        "skill_validation_details": skill_validation_details,

        "experience_months": experience_months,

        "keyword_match": (
            jd_comparison_result.get("match_percentage", 0)
            if jd_comparison_result
            else 0
        ),
    }


# ======================================================
# HELPER FUNCTION: GENERATE RESUME STRENGTHS
# ======================================================

def _generate_strengths(
    parsed_resume: Dict,
    skills: List,
    projects: List,
    action_verbs: List,
    skill_validation: Dict,
    scores: Dict,
) -> List[str]:

    strengths = []

    if parsed_resume.get("experience"):
        strengths.append(
            "Has a dedicated Experience section"
        )

    if projects:
        strengths.append(
            "Includes a Projects section showcasing applied skills"
        )

    if parsed_resume.get("education"):
        strengths.append(
            "Education section is present"
        )

    if skills:
        strengths.append(
            "Clear Skills section with listed technologies"
        )

    if parsed_resume.get("professional_summary", "").strip():
        strengths.append(
            "Professional Summary provides a quick overview"
        )

    if len(skills) >= 8:
        strengths.append(
            f"Strong skill set — {len(skills)} skills detected"
        )

    if len(action_verbs) >= 5:
        strengths.append(
            f"Uses {len(action_verbs)} strong action verbs in bullet points"
        )

    validated = skill_validation.get(
        "validated_skills", []
    )

    if len(validated) >= 3:
        strengths.append(
            f"{len(validated)} skills are backed by project/experience evidence"
        )

    if scores.get("formatting_score", 0) >= 16:
        strengths.append(
            "Well-formatted and ATS-friendly structure"
        )

    if scores.get("content_score", 0) >= 20:
        strengths.append(
            "Content quality is high with measurable achievements"
        )

    return strengths
