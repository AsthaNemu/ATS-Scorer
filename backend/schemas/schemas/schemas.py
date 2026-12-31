

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --------------------------------------------------
# 1. Component Scores
# --------------------------------------------------

class ComponentScores(BaseModel):
    formatting: float = 0.0
    keywords: float = 0.0
    content: float = 0.0
    ats_compatibility: float = 0.0

    # Skill validation is reported separately.
    # Its score is not currently included in the overall ATS score.
    skill_validation: float = 0.0


# --------------------------------------------------
# 2. Job Description Comparison
# --------------------------------------------------

class JDComparison(BaseModel):
    match_percentage: float = 0.0
    semantic_similarity: float = 0.0
    matched_keywords: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    skills_gap: List[str] = Field(default_factory=list)


# --------------------------------------------------
# 3. Skill Validation Details
# --------------------------------------------------

class SkillValidationDetails(BaseModel):
    validated: List[Dict[str, Any]] = Field(default_factory=list)
    unvalidated: List[Dict[str, Any]] = Field(default_factory=list)
    total: int = 0
    validated_count: int = 0
    validation_pct: float = 0.0


# --------------------------------------------------
# 4. Individual Feedback / Issue
# --------------------------------------------------

class IssueDetail(BaseModel):
    issue_title: str
    severity_level: str
    ats_impact: str
    explanation: str
    where_it_appears: str
    how_to_fix: str

    action_items: List[str] = Field(default_factory=list)

    example_improvement: str = ""


# --------------------------------------------------
# 5. Overall Feedback Summary
# --------------------------------------------------

class OverallFeedback(BaseModel):
    overall_assessment: str = ""

    overall_score: float = 0.0
    score_interpretation: str = ""

    strengths: List[str] = Field(default_factory=list)
    critical_issues: List[str] = Field(default_factory=list)

    detected_issues: List[Dict[str, Any]] = Field(default_factory=list)

    priority_improvements: List[Dict[str, Any]] = Field(
    default_factory=list
)


# --------------------------------------------------
# 6. Final Analysis Response
# --------------------------------------------------

class AnalysisResponse(BaseModel):

    # Overall ATS score
    ats_score: float

    # Individual component scores
    component_scores: ComponentScores

    # Summary and detailed feedback
    issues_summary: OverallFeedback

  

    # JD comparison
    jd_match_analysis: Optional[JDComparison] = None

    # Skill validation
    skill_validation_details: Optional[SkillValidationDetails] = None

    # Additional resume information
    strengths: List[str] = Field(default_factory=list)

    interpretation: str = ""

    skills: List[str] = Field(default_factory=list)

    matched_keywords: List[str] = Field(default_factory=list)

    missing_keywords: List[str] = Field(default_factory=list)

    experience_months: int = 0

    # Keyword matching percentage
    keyword_match: float = 0.0
