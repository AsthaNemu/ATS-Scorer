


import re
from typing import List, Dict, Any, Optional

from backend.schemas.schemas.schemas import IssueDetail


def analyze_issues(
    resume_text: str,
    parsed_resume: Dict,
    skills: List[str],
    projects: List[Dict],
    action_verbs: List[str],
    skill_validation: Dict,
    scores: Dict,
    contact_info: Optional[Dict] = None,
) -> List[IssueDetail]:

    detected = []

    # --------------------------------------------------
    # 1. VALIDATE INPUT DATA
    # --------------------------------------------------

    if not isinstance(resume_text, str):
        resume_text = ""

    if not isinstance(parsed_resume, dict):
        parsed_resume = {}

    if not isinstance(skills, list):
        skills = []

    if not isinstance(projects, list):
        projects = []

    if not isinstance(action_verbs, list):
        action_verbs = []

    if not isinstance(skill_validation, dict):
        skill_validation = {}

    if not isinstance(scores, dict):
        scores = {}

    if not isinstance(contact_info, dict):
        contact_info = {}

    # --------------------------------------------------
    # 2. EXTRACT STRUCTURED INFORMATION
    # --------------------------------------------------

    experience = parsed_resume.get("experience", [])
    education = parsed_resume.get("education", [])
    resume_projects = parsed_resume.get("projects", [])

    experience = experience if isinstance(experience, list) else []
    education = education if isinstance(education, list) else []
    resume_projects = resume_projects if isinstance(resume_projects, list) else []

    exp_entries = [e for e in experience if isinstance(e, dict)]
    edu_entries = [e for e in education if isinstance(e, dict)]
    proj_entries = [p for p in resume_projects if isinstance(p, dict)]

    summary = parsed_resume.get("professional_summary", "")
    summary = summary.strip() if isinstance(summary, str) else ""

    resume_lower = resume_text.lower()

    experience_text = "\n".join(
        e.get("description", "")
        for e in exp_entries
        if isinstance(e.get("description"), str)
    )

    # --------------------------------------------------
    # 3. MISSING PROJECTS SECTION
    # --------------------------------------------------

    has_projects_signal = any(
        keyword in resume_lower
        for keyword in [
            "project",
            "github.com",
            "deployed",
            "developed a",
            "built a",
            "implemented a",
            "created a",
        ]
    )

    if not proj_entries and not projects and not has_projects_signal:

        detected.append(IssueDetail(
            issue_title="Missing Projects Section",
            severity_level="High",
            ats_impact="High",
            explanation=(
                "No projects section or clear project evidence was detected. "
                "Projects help demonstrate how you have applied your technical skills."
            ),
            where_it_appears="Resume structure",
            how_to_fix=(
                "Add a Projects section containing relevant academic, personal, "
                "or professional projects."
            ),
            action_items=[
                "Add a PROJECTS section.",
                "Include 2–3 relevant projects.",
                "Mention technologies used.",
                "Explain your contribution and the outcome.",
                "Include GitHub or demo links when available.",
            ],
            example_improvement=(
                "PROJECTS\n"
                "Resume Analyzer — Python, FastAPI, NLP\n"
                "Developed a resume analysis application that compares "
                "resume skills against job requirements."
            ),
        ))

    # --------------------------------------------------
    # 4. MISSING EXPERIENCE SECTION
    # --------------------------------------------------

    has_experience_signal = any(
        keyword in resume_lower
        for keyword in [
            "internship",
            "intern",
            "work experience",
            "professional experience",
            "worked at",
            "freelance",
        ]
    )

    if not exp_entries and not has_experience_signal:

        detected.append(IssueDetail(
            issue_title="Work Experience Not Listed",
            severity_level="Low",
            ats_impact="Low",
            explanation=(
                "No formal work experience or internship was detected. "
                "This is not necessarily a weakness for a fresher or student."
            ),
            where_it_appears="Experience section",
            how_to_fix=(
                "If you have completed internships, freelance assignments, "
                "volunteering, or relevant professional work, consider adding "
                "an Experience section. Otherwise, your projects can demonstrate "
                "your practical skills."
            ),
            action_items=[
                "Add an EXPERIENCE section if you have relevant work experience.",
                "Include internships or freelance assignments when applicable.",
                "Mention your role, organization, responsibilities, and achievements.",
                "If you are a fresher, continue highlighting relevant projects.",
            ],
            example_improvement=(
                "EXPERIENCE\n"
                "Software Engineering Intern — XYZ Company\n"
                "Developed REST APIs and improved backend functionality."
            ),
        ))

    # --------------------------------------------------
    # 5. MISSING EDUCATION SECTION
    # --------------------------------------------------

    has_education_signal = any(
        keyword in resume_lower
        for keyword in [
            "b.tech",
            "btech",
            "b.e.",
            "b.sc",
            "m.tech",
            "bachelor",
            "master",
            "university",
            "college",
            "institute",
            "cgpa",
            "gpa",
            "diploma",
        ]
    )

    if not edu_entries and not has_education_signal:

        detected.append(IssueDetail(
            issue_title="Missing Education Section",
            severity_level="Moderate",
            ats_impact="Medium",
            explanation=(
                "No education information was detected in the structured "
                "resume data or resume text."
            ),
            where_it_appears="Education section",
            how_to_fix=(
                "Add your degree, institution, graduation year, "
                "and academic performance if relevant."
            ),
            action_items=[
                "Add an EDUCATION section.",
                "Mention your degree and institution.",
                "Include your graduation year.",
                "Include CGPA or percentage if you want to highlight it.",
            ],
            example_improvement=(
                "EDUCATION\n"
                "B.Tech in Computer Science — ABC Institute\n"
                "Graduation: 2027 | CGPA: 8.4/10"
            ),
        ))

    # --------------------------------------------------
    # 6. MISSING OR WEAK SKILLS SECTION
    # --------------------------------------------------

    valid_skills = [
        skill.strip()
        for skill in skills
        if isinstance(skill, str) and skill.strip()
    ]

    if len(valid_skills) < 3:

        detected.append(IssueDetail(
            issue_title="Missing or Weak Skills Section",
            severity_level="High",
            ats_impact="High",
            explanation=(
                f"Only {len(valid_skills)} skills were detected. "
                "A dedicated Skills section helps recruiters identify "
                "your technical capabilities."
            ),
            where_it_appears="Skills section",
            how_to_fix=(
                "Add a dedicated Technical Skills section with relevant "
                "programming languages, frameworks, and tools."
            ),
            action_items=[
                "Add a TECHNICAL SKILLS section.",
                "Organize skills into categories.",
                "Include relevant programming languages and frameworks.",
                "Only list skills you can demonstrate.",
            ],
            example_improvement=(
                "TECHNICAL SKILLS\n"
                "Languages: Python, Java, SQL\n"
                "Frameworks: FastAPI, React\n"
                "Tools: Git, Docker, PostgreSQL"
            ),
        ))

    # --------------------------------------------------
    # 7. SKILLS WITHOUT SUPPORTING EVIDENCE
    # --------------------------------------------------

    unvalidated = skill_validation.get("unvalidated_skills", [])
    validated = skill_validation.get("validated_skills", [])

    if not isinstance(unvalidated, list):
        unvalidated = []

    if not isinstance(validated, list):
        validated = []

    # Extract validated skill names.
    validated_names = []

    for item in validated:

        if isinstance(item, dict):
            name = item.get("skill", "")

        elif isinstance(item, str):
            name = item

        else:
            continue

        if isinstance(name, str) and name.strip():
            validated_names.append(name.strip())

    # Extract unvalidated skill names.
    unvalidated_names = []

    for item in unvalidated:

        if isinstance(item, dict):
            name = item.get("skill", "")

        elif isinstance(item, str):
            name = item

        else:
            continue

        if isinstance(name, str) and name.strip():
            unvalidated_names.append(name.strip())

    # Remove duplicates.
    validated_names = list(dict.fromkeys(validated_names))
    unvalidated_names = list(dict.fromkeys(unvalidated_names))

    total_skills = len(validated_names) + len(unvalidated_names)

    if total_skills > 0 and unvalidated_names:

        unvalidated_count = len(unvalidated_names)

        percentage = round(
            unvalidated_count / total_skills * 100,
            1,
        )

        displayed_skills = unvalidated_names[:8]

        # Recommendations are general and grouped.
        # We do not demand a separate project for every skill.

        action_items = [
            "Prioritize demonstrating skills that are important for your target job.",
            "Group related technologies in existing project descriptions where applicable.",
            "Mention tools and technologies you genuinely used while explaining your contribution.",
            "Use academic projects, personal projects, internships, or genuine practical experience as evidence.",
            "Remove only skills that you cannot confidently explain or demonstrate.",
        ]

        detected.append(IssueDetail(
            issue_title="Some Skills Lack Supporting Evidence",
            severity_level=(
                "Low" if percentage < 50 else "Moderate"
            ),
            ats_impact=(
                "Low" if percentage < 50 else "Medium"
            ),
            explanation=(
                f"{unvalidated_count} out of {total_skills} listed skills "
                f"({percentage}%) could not be verified through the available "
                "project or experience descriptions. This does not necessarily "
                "mean these skills are incorrect. They may simply lack explicit "
                "evidence in the resume."
            ),
            where_it_appears=(
                "Skills without supporting evidence: "
                + ", ".join(displayed_skills)
            ),
            how_to_fix=(
                "You do not need a separate project for every skill. "
                "Where appropriate, demonstrate related technologies together "
                "through existing projects or experience. Keep genuine skills "
                "that you can confidently explain. Remove only skills that "
                "you cannot demonstrate."
            ),
            action_items=action_items,
            example_improvement=(
                "PROJECT: Inventory Management System\n"
                "Technologies: Java, SQL, PostgreSQL, Git\n"
                "Developed inventory management functionality using Java "
                "and PostgreSQL. Implemented SQL queries for managing product "
                "and stock records and used Git for version control."
            ),
        ))

    # --------------------------------------------------
    # 8. WEAK ACTION VERBS
    # --------------------------------------------------

    description_lines = [
        line.strip()
        for exp in exp_entries
        if isinstance(exp.get("description"), str)
        for line in exp["description"].split("\n")
        if line.strip()
    ]

    valid_action_verbs = [
        verb for verb in action_verbs
        if isinstance(verb, str) and verb.strip()
    ]

    if len(description_lines) > 3 and len(valid_action_verbs) < 3:

        detected.append(IssueDetail(
            issue_title="Weak Action Verbs",
            severity_level="Moderate",
            ats_impact="Medium",
            explanation=(
                "Your experience descriptions may not use enough strong "
                "action verbs to communicate your contributions."
            ),
            where_it_appears="Experience section",
            how_to_fix=(
                "Begin bullet points with clear action verbs describing "
                "what you accomplished."
            ),
            action_items=[
                "Use verbs such as Developed, Designed, Implemented, and Optimized.",
                "Avoid repetitive phrases such as Worked on or Responsible for.",
                "Describe your individual contribution.",
            ],
            example_improvement=(
                "Before: Responsible for developing backend APIs.\n"
                "After: Developed REST APIs using FastAPI."
            ),
        ))

    # --------------------------------------------------
    # 9. NO QUANTIFIABLE ACHIEVEMENTS
    # --------------------------------------------------

    number_pattern = r"\b\d+(?:\.\d+)?%?\b"

    has_metrics = bool(
        re.search(number_pattern, experience_text)
    )

    if experience_text.strip() and not has_metrics:

        detected.append(IssueDetail(
            issue_title="No Quantifiable Achievements Found",
            severity_level="Moderate",
            ats_impact="Medium",
            explanation=(
                "Your experience descriptions do not contain measurable "
                "outcomes that demonstrate the impact of your work."
            ),
            where_it_appears="Experience section",
            how_to_fix=(
                "Include genuine measurable results wherever available."
            ),
            action_items=[
                "Mention the number of users or requests handled, if known.",
                "Include genuine performance improvements.",
                "Describe time saved or tasks automated when measurable.",
                "Do not invent metrics.",
            ],
            example_improvement=(
                "Before: Improved application performance.\n"
                "After: Reduced API response time by 30% through caching, "
                "if supported by actual measurements."
            ),
        ))

    # --------------------------------------------------
    # 10. MISSING CONTACT INFORMATION
    # --------------------------------------------------

    missing_contacts = []

    for field, label in [
        ("email", "email"),
        ("phone", "phone number"),
    ]:

        value = contact_info.get(field)

        if not isinstance(value, str) or not value.strip():
            missing_contacts.append(label)

    if missing_contacts:

        detected.append(IssueDetail(
            issue_title="Incomplete Contact Information",
            severity_level="High",
            ats_impact="High",
            explanation=(
                "Your resume appears to be missing important contact "
                f"information: {', '.join(missing_contacts)}."
            ),
            where_it_appears="Header or contact section",
            how_to_fix=(
                "Ensure recruiters can contact you using a valid email "
                "address and phone number."
            ),
            action_items=[
                f"Add your {item} to the resume header."
                for item in missing_contacts
            ],
            example_improvement=(
                "Name\n"
                "Email | Phone Number\n"
                "LinkedIn | GitHub"
            ),
        ))

    # --------------------------------------------------
    # 11. POOR FORMATTING
    # --------------------------------------------------

    formatting_score = scores.get("formatting_score", 20)

    try:
        formatting_score = float(formatting_score)
    except (ValueError, TypeError):
        formatting_score = 20.0

    if formatting_score < 10:

        detected.append(IssueDetail(
            issue_title="Poor Resume Formatting",
            severity_level="High",
            ats_impact="High",
            explanation=(
                f"Your formatting score is {formatting_score}/20. "
                "The resume may contain structural or formatting problems."
            ),
            where_it_appears="Overall resume structure",
            how_to_fix=(
                "Use clear section headings, consistent formatting, "
                "and a readable layout."
            ),
            action_items=[
                "Use standard section headings.",
                "Maintain consistent bullet points.",
                "Use readable fonts and spacing.",
                "Check whether important information is extracted correctly.",
            ],
            example_improvement=(
                "Recommended structure:\n"
                "CONTACT INFORMATION\n"
                "PROFESSIONAL SUMMARY\n"
                "SKILLS\n"
                "EXPERIENCE\n"
                "PROJECTS\n"
                "EDUCATION"
            ),
        ))

    # --------------------------------------------------
    # 12. MISSING PROFESSIONAL SUMMARY
    # --------------------------------------------------

    if not summary:

        detected.append(IssueDetail(
            issue_title="Missing Professional Summary",
            severity_level="Low",
            ats_impact="Low",
            explanation=(
                "A professional summary was not detected. "
                "A concise summary can help recruiters understand "
                "your profile quickly."
            ),
            where_it_appears="Top of resume",
            how_to_fix=(
                "Consider adding a short summary highlighting "
                "your education, skills, and career focus."
            ),
            action_items=[
                "Write 2–3 concise sentences.",
                "Mention your key technical skills.",
                "Highlight relevant experience or projects.",
                "Tailor the summary to your target role.",
            ],
            example_improvement=(
                "Computer Science undergraduate with experience in "
                "Python, machine learning, and backend development. "
                "Interested in building practical AI applications."
            ),
        ))

    return detected

    # --------------------------------------------------
    # 8. WEAK ACTION VERBS
    # --------------------------------------------------

    description_lines = [
        line.strip()
        for exp in exp_entries
        if isinstance(exp.get("description"), str)
        for line in exp["description"].split("\n")
        if line.strip()
    ]

    valid_action_verbs = [
        verb for verb in action_verbs
        if isinstance(verb, str) and verb.strip()
    ]

    if len(description_lines) > 3 and len(valid_action_verbs) < 3:

        detected.append(IssueDetail(
            issue_title="Weak Action Verbs",
            severity_level="Moderate",
            ats_impact="Medium",
            explanation=(
                "Your experience descriptions may not use enough strong "
                "action verbs to communicate your contributions."
            ),
            where_it_appears="Experience section",
            how_to_fix=(
                "Begin bullet points with clear action verbs describing "
                "what you accomplished."
            ),
            action_items=[
                "Use verbs such as Developed, Designed, Implemented, and Optimized.",
                "Avoid repetitive phrases such as Worked on or Responsible for.",
                "Describe your individual contribution.",
            ],
            example_improvement=(
                "Before: Responsible for developing backend APIs.\n"
                "After: Developed REST APIs using FastAPI."
            ),
        ))

    # --------------------------------------------------
    # 9. NO QUANTIFIABLE ACHIEVEMENTS
    # --------------------------------------------------

    number_pattern = r"\b\d+(?:\.\d+)?%?\b"

    has_metrics = bool(
        re.search(number_pattern, experience_text)
    )

    if experience_text.strip() and not has_metrics:

        detected.append(IssueDetail(
            issue_title="No Quantifiable Achievements Found",
            severity_level="Moderate",
            ats_impact="Medium",
            explanation=(
                "Your experience descriptions do not contain measurable "
                "outcomes that demonstrate the impact of your work."
            ),
            where_it_appears="Experience section",
            how_to_fix=(
                "Include genuine measurable results wherever available."
            ),
            action_items=[
                "Mention the number of users or requests handled, if known.",
                "Include genuine performance improvements.",
                "Describe time saved or tasks automated when measurable.",
                "Do not invent metrics.",
            ],
            example_improvement=(
                "Before: Improved application performance.\n"
                "After: Reduced API response time by 30% through caching, "
                "if supported by actual measurements."
            ),
        ))

    # --------------------------------------------------
    # 10. MISSING CONTACT INFORMATION
    # --------------------------------------------------

    missing_contacts = []

    for field, label in [
        ("email", "email"),
        ("phone", "phone number"),
    ]:

        value = contact_info.get(field)

        if not isinstance(value, str) or not value.strip():
            missing_contacts.append(label)

    if missing_contacts:

        detected.append(IssueDetail(
            issue_title="Incomplete Contact Information",
            severity_level="High",
            ats_impact="High",
            explanation=(
                "Your resume appears to be missing important contact "
                f"information: {', '.join(missing_contacts)}."
            ),
            where_it_appears="Header or contact section",
            how_to_fix=(
                "Ensure recruiters can contact you using a valid email "
                "address and phone number."
            ),
            action_items=[
                f"Add your {item} to the resume header."
                for item in missing_contacts
            ],
            example_improvement=(
                "Name\n"
                "Email | Phone Number\n"
                "LinkedIn | GitHub"
            ),
        ))

    # --------------------------------------------------
    # 11. POOR FORMATTING
    # --------------------------------------------------

    formatting_score = scores.get("formatting_score", 20)

    try:
        formatting_score = float(formatting_score)
    except (ValueError, TypeError):
        formatting_score = 20.0

    if formatting_score < 10:

        detected.append(IssueDetail(
            issue_title="Poor Resume Formatting",
            severity_level="High",
            ats_impact="High",
            explanation=(
                f"Your formatting score is {formatting_score}/20. "
                "The resume may contain structural or formatting problems."
            ),
            where_it_appears="Overall resume structure",
            how_to_fix=(
                "Use clear section headings, consistent formatting, "
                "and a readable layout."
            ),
            action_items=[
                "Use standard section headings.",
                "Maintain consistent bullet points.",
                "Use readable fonts and spacing.",
                "Check whether important information is extracted correctly.",
            ],
            example_improvement=(
                "Recommended structure:\n"
                "CONTACT INFORMATION\n"
                "PROFESSIONAL SUMMARY\n"
                "SKILLS\n"
                "EXPERIENCE\n"
                "PROJECTS\n"
                "EDUCATION"
            ),
        ))

    # --------------------------------------------------
    # 12. MISSING PROFESSIONAL SUMMARY
    # --------------------------------------------------

    if not summary:

        detected.append(IssueDetail(
            issue_title="Missing Professional Summary",
            severity_level="Low",
            ats_impact="Low",
            explanation=(
                "A professional summary was not detected. "
                "A concise summary can help recruiters understand "
                "your profile quickly."
            ),
            where_it_appears="Top of resume",
            how_to_fix=(
                "Consider adding a short summary highlighting "
                "your education, skills, and career focus."
            ),
            action_items=[
                "Write 2–3 concise sentences.",
                "Mention your key technical skills.",
                "Highlight relevant experience or projects.",
                "Tailor the summary to your target role.",
            ],
            example_improvement=(
                "Computer Science undergraduate with experience in "
                "Python, machine learning, and backend development. "
                "Interested in building practical AI applications."
            ),
        ))

    return detected


# --------------------------------------------------
# 2. GENERATE OVERALL FEEDBACK
# --------------------------------------------------

def generate_overall_feedback(
    overall_score: float,
    score_interpretation: str,
    strengths: List[str],
    critical_issues: List[str],
    detected_issues: List[IssueDetail],
) -> Dict[str, Any]:

    # --------------------------------------------------
    # 1. VALIDATE INPUTS
    # --------------------------------------------------

    try:
        overall_score = float(overall_score)
    except (ValueError, TypeError):
        overall_score = 0.0

    overall_score = round(
        min(100.0, max(0.0, overall_score)),
        2,
    )

    if not isinstance(score_interpretation, str):
        score_interpretation = "Not available"

    if not isinstance(strengths, list):
        strengths = []

    if not isinstance(critical_issues, list):
        critical_issues = []

    if not isinstance(detected_issues, list):
        detected_issues = []

    # --------------------------------------------------
    # 2. GENERATE OVERALL ASSESSMENT
    # --------------------------------------------------

    if overall_score >= 85:

        assessment = (
            "Your resume is well structured and demonstrates "
            "strong overall ATS compatibility."
        )

    elif overall_score >= 70:

        assessment = (
            "Your resume has a good foundation but needs "
            "some improvements to strengthen its effectiveness."
        )

    elif overall_score >= 50:

        assessment = (
            "Your resume needs improvement in several areas "
            "to become more effective for ATS screening."
        )

    else:

        assessment = (
            "Your resume requires significant improvements "
            "in structure, content, and ATS compatibility."
        )

    # --------------------------------------------------
    # 3. FILTER VALID DETECTED ISSUES
    # --------------------------------------------------

    valid_issues = []

    for issue in detected_issues:

        if isinstance(issue, IssueDetail):
            valid_issues.append(issue)

        elif isinstance(issue, dict):

            try:
                valid_issues.append(IssueDetail(**issue))
            except Exception:
                continue

    # --------------------------------------------------
    # 4. PRIORITIZE ISSUES
    # --------------------------------------------------

    severity_order = {
        "critical": 0,
        "high": 1,
        "moderate": 2,
        "medium": 2,
        "low": 3,
    }

    sorted_issues = sorted(
        valid_issues,
        key=lambda issue: severity_order.get(
            issue.severity_level.lower(),
            4,
        ),
    )

    priority_improvements = []

    for issue in sorted_issues:

        priority_improvements.append({
            "issue": issue.issue_title,
            "severity": issue.severity_level,
            "ats_impact": issue.ats_impact,
            "explanation": issue.explanation,
            "how_to_fix": issue.how_to_fix,
            "action_items": issue.action_items,
        })

    # --------------------------------------------------
    # 5. GENERATE FINAL FEEDBACK
    # --------------------------------------------------

    feedback = {
        "overall_assessment": assessment,

        "overall_score": overall_score,

        "score_interpretation": score_interpretation,

        "strengths": strengths,

        "critical_issues": critical_issues,

        "detected_issues": [
            issue.model_dump()
            if hasattr(issue, "model_dump")
            else issue.dict()
            for issue in valid_issues
        ],

        "priority_improvements": priority_improvements,
    }

    return feedback
