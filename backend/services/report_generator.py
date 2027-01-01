

import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from backend.schemas.schemas.schemas import (
    AnalysisResponse,
    ComponentScores,
    IssueDetail,
    JDComparison,
    SkillValidationDetails,
)


# --------------------------------
# 1. Configure Jinja2 environment
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = BASE_DIR / "templates"

env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(["html", "xml"])
)


# --------------------------------
# 2. Helper: Convert objects to dict
# --------------------------------

def to_dict(item):

    if isinstance(item, dict):
        return item

    if hasattr(item, "model_dump"):
        return item.model_dump()

    if hasattr(item, "dict"):
        return item.dict()

    return {}


# --------------------------------
# 3. Helper: Safely convert numbers
# --------------------------------

def safe_float(value, default=0.0):

    try:
        return float(value)
    except (ValueError, TypeError):
        return default


# --------------------------------
# 4. Helper: Normalize list of objects
# --------------------------------

def normalize_list(items):

    if not isinstance(items, list):
        return []

    normalized = []

    for item in items:

        if isinstance(item, dict):
            normalized.append(item)

        elif hasattr(item, "model_dump") or hasattr(item, "dict"):
            normalized.append(to_dict(item))

        else:
            normalized.append(item)

    return normalized


# --------------------------------
# 5. Helper: Extract strong action verbs
# --------------------------------

def extract_strong_action_verbs(strengths):

    for strength in strengths:

        if isinstance(strength, str):

            if "strong action verbs" in strength.lower():

                match = re.search(r"(\d+)", strength)

                if match:
                    return int(match.group(1))

    return 0


# --------------------------------
# 6. Generate HTML reports
# --------------------------------

def generate_html_reports(
    analysis_data: AnalysisResponse
) -> Dict[str, str]:

    # --------------------------------
    # Validate input
    # --------------------------------

    if isinstance(analysis_data, AnalysisResponse):
        analysis_data = to_dict(analysis_data)

    elif not isinstance(analysis_data, dict):
        raise TypeError(
            "analysis_data must be an AnalysisResponse object or dictionary"
        )

    # --------------------------------
    # 1. Extract timestamp
    # --------------------------------

    now = datetime.now().strftime("%d %B %Y, %H:%M:%S")

    # --------------------------------
    # 2. Overall score and interpretation
    # --------------------------------

    overall_score = safe_float(
        analysis_data.get("ats_score", 0)
    )

    overall_score = round(
        max(0.0, min(100.0, overall_score)), 2
    )

    interpretation = analysis_data.get(
        "interpretation", "Not available"
    )

    # --------------------------------
    # 3. Extract component scores
    # --------------------------------

    cs = to_dict(
        analysis_data.get("component_scores") or {}
    )

    component_scores = {
        "formatting": safe_float(cs.get("formatting", 0)),
        "keywords": safe_float(cs.get("keywords", 0)),
        "content": safe_float(cs.get("content", 0)),
        "ats_compatibility": safe_float(
            cs.get("ats_compatibility", 0)
        ),
        "skill_validation": safe_float(
            cs.get("skill_validation", 0)
        ),
    }

    # --------------------------------
    # 4. Calculate progress percentages
    # --------------------------------

    def pct(score, max_score):

        if max_score <= 0:
            return 0

        return min(
            100,
            max(0, round(score / max_score * 100))
        )

    component_pct = {
        "formatting": pct(component_scores["formatting"], 20),
        "keywords": pct(component_scores["keywords"], 25),
        "content": pct(component_scores["content"], 25),
        "ats_compatibility": pct(
            component_scores["ats_compatibility"], 30
        ),
        "skill_validation": pct(
            component_scores["skill_validation"], 15
        ),
    }

    # --------------------------------
    # 5. Extract issues summary
    # --------------------------------

    issues_summary = to_dict(
        analysis_data.get("issues_summary") or {}
    )

    # --------------------------------
    # 6. Extract detected issues
    # --------------------------------

    raw_feedback = issues_summary.get(
        "detected_issues",
        analysis_data.get("detailed_feedback", [])
    )

    detailed_feedback = normalize_list(raw_feedback)

    # Keep only dictionary-based issue records
    detailed_feedback = [
        item for item in detailed_feedback
        if isinstance(item, dict)
    ]

    # --------------------------------
    # 7. Categorize issues by severity
    # --------------------------------

    high_priority = []
    medium_priority = []
    low_priority = []

    for feedback in detailed_feedback:

        severity = str(
            feedback.get("severity_level", "")
        ).strip().lower()

        if severity == "high":
            high_priority.append(feedback)

        elif severity in ("moderate", "medium"):
            medium_priority.append(feedback)

        elif severity in ("low", "info", "informational"):
            low_priority.append(feedback)

    # --------------------------------
    # 8. Extract strengths
    # --------------------------------

    strengths = analysis_data.get("strengths")

    if not isinstance(strengths, list) or not strengths:
        strengths = issues_summary.get("strengths", [])

    if not isinstance(strengths, list):
        strengths = []

    strong_action_verbs = extract_strong_action_verbs(
        strengths
    )

    # --------------------------------
    # 9. Extract critical issues
    # --------------------------------

    critical_issues = normalize_list(
        issues_summary.get("critical_issues", [])
    )

    overall_assessment = issues_summary.get(
        "overall_assessment", ""
    )

    # --------------------------------
    # 10. Extract priority improvements
    # --------------------------------

    priority_improvements = normalize_list(
        issues_summary.get("priority_improvements", [])
    )

    # Normalize improvement objects
    normalized_improvements = []

    for improvement in priority_improvements:

        if isinstance(improvement, dict):

            normalized_improvements.append({
                "issue": improvement.get(
                    "issue",
                    improvement.get("issue_title", "Improvement")
                ),

                "severity": improvement.get(
                    "severity",
                    improvement.get("severity_level", "Not specified")
                ),

                "ats_impact": improvement.get(
                    "ats_impact", "Not specified"
                ),

                "explanation": improvement.get(
                    "explanation", ""
                ),

                "how_to_fix": improvement.get(
                    "how_to_fix", ""
                ),

                "action_items": normalize_list(
                    improvement.get("action_items", [])
                ),
            })

        elif isinstance(improvement, str):
            normalized_improvements.append({
                "issue": improvement,
                "severity": "Not specified",
                "ats_impact": "Not specified",
                "explanation": "",
                "how_to_fix": "",
                "action_items": [],
            })

    priority_improvements = normalized_improvements

    # --------------------------------
    # 11. Extract skill validation details
    # --------------------------------

    svd_raw = to_dict(
        analysis_data.get("skill_validation_details") or {}
    )

    validated_skills = normalize_list(
        svd_raw.get("validated", [])
    )

    unvalidated_skills = normalize_list(
        svd_raw.get("unvalidated", [])
    )

    total_skills = svd_raw.get(
        "total",
        len(validated_skills) + len(unvalidated_skills)
    )

    validated_count = svd_raw.get(
        "validated_count",
        len(validated_skills)
    )

    validation_pct = safe_float(
        svd_raw.get(
            "validation_pct",
            (
                validated_count / total_skills * 100
                if safe_float(total_skills) > 0
                else 0
            )
        )
    )

    # --------------------------------
    # 12. Extract job description analysis
    # --------------------------------

    jd_raw = analysis_data.get(
        "jd_match_analysis",
        analysis_data.get("jd_analysis")
    )

    jd_analysis = (
        to_dict(jd_raw)
        if jd_raw is not None
        else None
    )

    # --------------------------------
    # 13. Extract keyword match
    # --------------------------------

    keyword_match = safe_float(
        analysis_data.get("keyword_match", 0)
    )

    # --------------------------------
    # 14. Extract score colour
    # --------------------------------

    if overall_score >= 80:
        score_color = "#16a34a"

    elif overall_score >= 60:
        score_color = "#d97706"

    else:
        score_color = "#dc2626"

    # --------------------------------
    # 15. Prepare shared template context
    # --------------------------------

    context = {

        "timestamp": now,

        "overall_score": overall_score,
        "score_color": score_color,
        "interpretation": interpretation,

        "component_scores": component_scores,
        "component_pct": component_pct,

        "keyword_match": keyword_match,

        "strengths": strengths,
        "strong_action_verbs": strong_action_verbs,

        "issues_summary": issues_summary,
        "overall_assessment": overall_assessment,

        "critical_issues": critical_issues,

        "high_priority": high_priority,
        "medium_priority": medium_priority,
        "low_priority": low_priority,

        "all_feedback": detailed_feedback,
        "detected_issues": detailed_feedback,

        "priority_improvements": priority_improvements,

        "validated_skills": validated_skills,
        "unvalidated_skills": unvalidated_skills,

        "total_skills": total_skills,
        "validated_count": validated_count,
        "validation_pct": validation_pct,

        "jd_analysis": jd_analysis,
    }

    # --------------------------------
    # 16. Generate individual HTML reports
    # --------------------------------

    reports = {

        "summary": env.get_template(
            "summary.html"
        ).render(**context),

        "skill_report": env.get_template(
            "action_items.html"
        ).render(**context),

        "jd_report": env.get_template(
            "jd_comparison.html"
        ).render(**context),

        "recommendations": env.get_template(
            "recommendations.html"
        ).render(**context),
    }

    return reports
