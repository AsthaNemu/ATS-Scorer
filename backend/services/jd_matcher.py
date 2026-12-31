
import logging
import re
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
from rapidfuzz import fuzz
from sentence_transformers import SentenceTransformer

from backend.utils.matching import SKILL_ALIASES
from backend.utils.file_utils import get_default_jd_comparison_results
from backend.core.config import JD_KEYWORD_WEIGHT, JD_SEMANTIC_WEIGHT


logger = logging.getLogger("ats_resume_scorer")


# ============================================================
# 1. TEXT NORMALIZATION
# ============================================================

def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        return ""

    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)

    return text


def standardize_skill(
    text: str,
    mapping: Optional[Dict[str, str]] = None
) -> str:

    if not isinstance(text, str):
        return ""

    text = normalize_text(text)

    aliases = mapping if isinstance(mapping, dict) else SKILL_ALIASES

    return aliases.get(text, text)


# ============================================================
# 2. EXACT SKILL MATCHING
# ============================================================

def exact_skill_match(
    resume_skills: List[str],
    jd_skills: List[str]
) -> Dict[str, List[str]]:

    resume_skills = resume_skills if isinstance(resume_skills, list) else []
    jd_skills = jd_skills if isinstance(jd_skills, list) else []

    standardized_resume = {
        standardize_skill(skill)
        for skill in resume_skills
        if isinstance(skill, str) and skill.strip()
    }

    matched_skills = []
    missing_skills = []

    for skill in jd_skills:

        if not isinstance(skill, str) or not skill.strip():
            continue

        standardized = standardize_skill(skill)

        if standardized in standardized_resume:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    return {
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
    }


# ============================================================
# 3. FUZZY SKILL MATCHING
# ============================================================

def fuzzy_skill_match(
    resume_skills: List[str],
    jd_skills: List[str],
    threshold: int = 85
) -> Dict[str, List[str]]:

    resume_skills = resume_skills if isinstance(resume_skills, list) else []
    jd_skills = jd_skills if isinstance(jd_skills, list) else []

    standardized_resume = [
        standardize_skill(skill)
        for skill in resume_skills
        if isinstance(skill, str) and skill.strip()
    ]

    matched_skills = []
    missing_skills = []

    for skill in jd_skills:

        if not isinstance(skill, str) or not skill.strip():
            continue

        standardized = standardize_skill(skill)

        if standardized in standardized_resume:
            matched_skills.append(skill)
            continue

        best_match = max(
            (
                fuzz.token_sort_ratio(standardized, resume_skill)
                for resume_skill in standardized_resume
            ),
            default=0
        )

        if best_match >= threshold:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    return {
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
    }


# ============================================================
# 4. SEMANTIC SIMILARITY
# ============================================================

def calculate_semantic_similarity(
    resume_text: str,
    jd_text: str,
    embedder: SentenceTransformer
) -> float:

    if not isinstance(resume_text, str) or not isinstance(jd_text, str):
        return 0.0

    if not resume_text.strip() or not jd_text.strip() or embedder is None:
        return 0.0

    try:

        embeddings = embedder.encode(
            [resume_text[:5000], jd_text[:5000]],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        similarity = float(np.dot(embeddings[0], embeddings[1]))

        if not np.isfinite(similarity):
            return 0.0

        return round(max(0.0, min(1.0, similarity)), 4)

    except Exception as exc:

        logger.warning(
            "Semantic similarity calculation failed: %s",
            exc
        )

        return 0.0


# ============================================================
# 5. KEYWORD MATCHING
# ============================================================

def calculate_keyword_match(
    resume_keywords: List[str],
    jd_keywords: List[str]
) -> Dict[str, Any]:

    resume_keywords = (
        resume_keywords if isinstance(resume_keywords, list) else []
    )

    jd_keywords = (
        jd_keywords if isinstance(jd_keywords, list) else []
    )

    standardized_resume = {
        standardize_skill(keyword)
        for keyword in resume_keywords
        if isinstance(keyword, str) and keyword.strip()
    }

    matched_keywords = []
    missing_keywords = []

    for keyword in jd_keywords:

        if not isinstance(keyword, str) or not keyword.strip():
            continue

        standardized = standardize_skill(keyword)

        if standardized in standardized_resume:
            matched_keywords.append(keyword)
        else:
            missing_keywords.append(keyword)

    total_keywords = len(matched_keywords) + len(missing_keywords)

    match_percentage = (
        len(matched_keywords) / total_keywords * 100
        if total_keywords > 0
        else 0.0
    )

    return {
        "match_percentage": round(match_percentage, 2),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
    }


# ============================================================
# 6. FINAL MATCH PERCENTAGE
# ============================================================

def calculate_match_percentage(
    keyword_match_percentage: float,
    semantic_similarity: float
) -> float:

    try:
        keyword_match_percentage = float(keyword_match_percentage)
        semantic_similarity = float(semantic_similarity)
    except (ValueError, TypeError):
        return 0.0

    if not np.isfinite(keyword_match_percentage):
        keyword_match_percentage = 0.0

    if not np.isfinite(semantic_similarity):
        semantic_similarity = 0.0

    keyword_match_percentage = max(
        0.0, min(100.0, keyword_match_percentage)
    )

    semantic_similarity = max(
        0.0, min(1.0, semantic_similarity)
    )

    final_match = (
        keyword_match_percentage * JD_KEYWORD_WEIGHT
        + semantic_similarity * 100 * JD_SEMANTIC_WEIGHT
    )

    return round(max(0.0, min(100.0, final_match)), 2)


# ============================================================
# 7. IDENTIFY MISSING SKILLS
# ============================================================

def identify_missing_skills(
    resume_skills: List[str],
    required_skills: List[str],
    preferred_skills: Optional[List[str]] = None
) -> List[str]:

    preferred_skills = preferred_skills or []

    exact_results = exact_skill_match(
        resume_skills,
        required_skills + preferred_skills
    )

    fuzzy_results = fuzzy_skill_match(
        resume_skills,
        exact_results["missing_skills"]
    )

    return fuzzy_results["missing_skills"]


# ============================================================
# 8. SKILL GAP ANALYSIS
# ============================================================

def analyze_skill_gap(
    resume_skills: List[str],
    required_skills: List[str],
    preferred_skills: Optional[List[str]] = None
) -> Dict[str, Any]:

    preferred_skills = preferred_skills or []

    exact_results = exact_skill_match(
        resume_skills,
        required_skills
    )

    fuzzy_results = fuzzy_skill_match(
        resume_skills,
        exact_results["missing_skills"]
    )

    matched_required = (
        exact_results["matched_skills"]
        + fuzzy_results["matched_skills"]
    )

    missing_required = fuzzy_results["missing_skills"]

    preferred_results = fuzzy_skill_match(
        resume_skills,
        preferred_skills
    )

    matched_preferred = preferred_results["matched_skills"]
    missing_preferred = preferred_results["missing_skills"]

    return {
        "matched_required_skills": matched_required,
        "missing_required_skills": missing_required,
        "matched_preferred_skills": matched_preferred,
        "missing_preferred_skills": missing_preferred,
        "matched_skills": matched_required + matched_preferred,
        "missing_skills": missing_required + missing_preferred,
    }


# ============================================================
# 9. COMPARE RESUME WITH JOB DESCRIPTION
# ============================================================
def _deduplicate_keywords(keywords: List[str]) -> List[str]:
    unique_keywords = []
    seen = set()

    for keyword in keywords:
        if not isinstance(keyword, str):
            continue

        keyword = keyword.strip()

        if not keyword:
            continue

        normalized = keyword.casefold()

        if normalized not in seen:
            seen.add(normalized)
            unique_keywords.append(keyword)

    return unique_keywords


def compare_with_jd(
    resume_data: Dict,
    jd_data: Dict,
    embedder: SentenceTransformer
) -> Dict[str, Any]:

    if not isinstance(resume_data, dict):
        resume_data = {}

    if not isinstance(jd_data, dict):
        jd_data = {}

    resume_skills = resume_data.get("skills", [])
    resume_keywords = resume_data.get("keywords", [])

    required_skills = jd_data.get("required_skills", [])
    preferred_skills = jd_data.get("preferred_skills", [])
    jd_keywords = jd_data.get("keywords", [])

    if not isinstance(resume_skills, list):
        resume_skills = []

    if not isinstance(resume_keywords, list):
        resume_keywords = []

    if not isinstance(required_skills, list):
        required_skills = []

    if not isinstance(preferred_skills, list):
        preferred_skills = []

    if not isinstance(jd_keywords, list):
        jd_keywords = []

    # Include required and preferred skills in keyword comparison.
    all_jd_keywords =_deduplicate_keywords(
        jd_keywords + required_skills + preferred_skills

    )
      

    all_resume_keywords = _deduplicate_keywords(
        resume_keywords + resume_skills
    )

    # Step 1: Skill gap analysis
    skills_gap = analyze_skill_gap(
        resume_skills=resume_skills,
        required_skills=required_skills,
        preferred_skills=preferred_skills
    )

    # Step 2: Keyword matching
    keyword_results = calculate_keyword_match(
        resume_keywords=all_resume_keywords,
        jd_keywords=all_jd_keywords
    )

    # Step 3: Build resume text
    resume_parts = [
        resume_data.get("professional_summary", ""),
        resume_data.get("raw_text", ""),
    ]

    for project in resume_data.get("projects", []):
        if isinstance(project, dict):
            resume_parts.extend([
                project.get("title", ""),
                project.get("description", ""),
                " ".join(
                    item for item in project.get("technologies", [])
                    if isinstance(item, str)
                ) if isinstance(project.get("technologies", []), list) else "",
            ])

    for experience in resume_data.get("experience", []):
        if isinstance(experience, dict):
            resume_parts.extend([
                experience.get("job_title", ""),
                experience.get("company", ""),
                experience.get("description", ""),
            ])

    resume_text = " ".join(
        part for part in resume_parts
        if isinstance(part, str) and part.strip()
    )

    # Step 4: Build JD text
    jd_parts = [
        jd_data.get("description", ""),
        jd_data.get("job_title", ""),
        jd_data.get("company", ""),
        jd_data.get("requirements", ""),
    ]

    jd_text = " ".join(
        part for part in jd_parts
        if isinstance(part, str) and part.strip()
    )

    if not jd_text:
        jd_text = " ".join(all_jd_keywords)

    # Step 5: Semantic similarity
    semantic_score = calculate_semantic_similarity(
        resume_text=resume_text,
        jd_text=jd_text,
        embedder=embedder
    )

    # Step 6: Final match percentage
    final_match = calculate_match_percentage(
        keyword_match_percentage=keyword_results["match_percentage"],
        semantic_similarity=semantic_score
    )

    return {
        "match_percentage": final_match,
        "semantic_similarity": round(semantic_score * 100, 2),
        "matched_keywords": keyword_results["matched_keywords"],
        "missing_keywords": keyword_results["missing_keywords"],
        "skills_gap": skills_gap["missing_skills"],
        "matched_required_skills": skills_gap["matched_required_skills"],
        "missing_required_skills": skills_gap["missing_required_skills"],
        "matched_preferred_skills": skills_gap["matched_preferred_skills"],
        "missing_preferred_skills": skills_gap["missing_preferred_skills"],
    }


# ============================================================
# 10. MAIN JD MATCHING ENTRY POINT
# ============================================================

def analyze_jd_match(
    resume_data: Dict,
    jd_data: Optional[Dict],
    embedder: SentenceTransformer
) -> Dict[str, Any]:

    if not jd_data:
        return get_default_jd_comparison_results()

    try:

        result = compare_with_jd(
            resume_data=resume_data,
            jd_data=jd_data,
            embedder=embedder
        )

        result["_component_status"] = "success"
        result["_note"] = "Resume and job description comparison completed."

        return result

    except Exception as exc:

        logger.exception("JD matching failed: %s", exc)

        default_result = get_default_jd_comparison_results()
        default_result["_component_status"] = "failed"
        default_result["_note"] = "JD comparison could not be completed."

        return default_result
