import re
import spacy
import numpy as np
from typing import Any, Dict, List, Optional, Tuple
from sentence_transformers import SentenceTransformer
from backend.utils.file_utils import log_warning

INDIAN_PIN_PATTERN = r'\b[1-9]\d{5}\b'
US_ZIP_PATTERN = r'\b\d{5}(?:-\d{4})?\b'

STREET_ADDRESS_PATTERN = (
    r'\b\d+\s+[A-Za-z][A-Za-z\s]*\s+'
    r'(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|'
    r'Lane|Ln|Drive|Dr|Court|Ct|Circle|Cir|Way|Place|Pl)\b'
)

def detect_location_info(text:str, nlp:spacy.language)->Dict:
    location=[]
    if not isinstance(text,str) or not text.strip():
        return {
            "location_found":False,
            "detected_locations":[],
            "privacy_risk":"none",
            "recommendations":[],
            "penalty_applied": 0.0,
        }
    
    # Method 1: Detect geographical entities using spaCy NER
    doc=nlp(text)
    for ent in doc.ents:
        if ent.label_ in ["GPE","LOC"]:
            location.append({
                "text":ent.text,
                "type":ent.label_.lower(),
                "start":ent.start_char
            })
             # Method 2: Detect street addresses using Regex


    for match in re.finditer(
        STREET_ADDRESS_PATTERN,text, re.IGNORECASE
    ):
        location.append({
            "text":match.group(),
            "type":"address",
            "start":match.start()
        })
         # Method 3: Detect Indian PIN codes

    for match in re.finditer(
        INDIAN_PIN_PATTERN,text, re.IGNORECASE
    ):
        location.append({
            "text":match.group(),
            "type":"pin",
            "start":match.start()
        })
        # Method 4: Detect US ZIP codes
    for match in re.finditer(
        US_ZIP_PATTERN,text, re.IGNORECASE
    ):
        if len(match.group().replace("-", "")) == 5 and not re.fullmatch(INDIAN_PIN_PATTERN, match.group()):

            location.append({
                "text":match.group(),
                "type":"zip",
                "start":match.start()
            })

    has_address=False
    for loc in location:
        if loc['type']=='address':
            has_address=True
            break

    has_postal_code=False
    for loc in location:
        if loc['type'] in ['pin','zip']:
            has_postal_code=True
            break

     # Estimate privacy risk
    if has_address and has_postal_code:
        privacy_risk="high"

    elif has_address:
        privacy_risk="medium"

    elif has_postal_code:
        privacy_risk="low" 

    else:
        privacy_risk="none"

   # Generate recommendations
    recommendations = []

    if has_address:
        recommendations.append(
            "Consider removing your full residential address. "
            "A city and state are generally sufficient."
        )

    if has_postal_code:
        recommendations.append(
            "Consider removing your postal or PIN code "
            "to avoid sharing unnecessary location details."
        )

    if not recommendations:
        recommendations.append(
            "No unnecessary detailed location information detected."
        )
    penalty_map = {
        "none": 0.0,
        "low": 0.5,
        "medium": 1.0,
        "high": 2.0
    }

    penalty_applied = penalty_map[privacy_risk]
    return {
        "location_found": len(location) > 0,
        "detected_locations": location,
        "privacy_risk": privacy_risk,
        "recommendations": recommendations,
        "penalty_applied": penalty_applied
    }



def _calculate_semantic_similarity(
    skill: str,
    text: str,
    embedder: SentenceTransformer
) -> float:

    if (
        not isinstance(skill, str)
        or not skill.strip()
        or not isinstance(text, str)
        or not text.strip()
    ):
        return 0.0

    try:
        # Step 1: Split project text into meaningful sentences.
        sentences = [
            sentence.strip()
            for sentence in re.split(r'(?<=[.!?])\s+', text)
            if sentence.strip()
        ]

        if not sentences:
            return 0.0

        # Step 2: Generate skill embedding.
        skill_embedding = embedder.encode(
            skill,
            convert_to_tensor=False
        )

        # Step 3: Generate sentence embeddings.
        sentence_embeddings = embedder.encode(
            sentences,
            convert_to_tensor=False
        )

        # Step 4: Calculate skill vector norm.
        skill_norm = np.linalg.norm(skill_embedding)

        if skill_norm == 0:
            return 0.0

        # Step 5: Find maximum sentence similarity.
        similarities = []

        for sentence_embedding in sentence_embeddings:

            sentence_norm = np.linalg.norm(sentence_embedding)

            if sentence_norm == 0:
                continue

            similarity = np.dot(
                skill_embedding,
                sentence_embedding
            ) / (skill_norm * sentence_norm)

            similarities.append(
                float(max(0.0, min(1.0, similarity)))
            )

        # Step 6: Return highest similarity.
        return max(similarities, default=0.0)

    except Exception as e:
        log_warning(
            f"Similarity error for '{skill}': {e}",
            context="ats_scorer"
        )
        return 0.0

def _skill_matches(
    skill: str,
    text: str,
    embedder: SentenceTransformer,
    threshold: float
) -> Tuple[bool, float]:

    # Step 1: Validate inputs
    if not isinstance(skill, str) or not skill.strip():
        return False, 0.0

    if not isinstance(text, str) or not text.strip():
        return False, 0.0

    # Step 2: Exact and alias matching
    if _is_skill_mentioned(skill, text):
        return True, 1.0

    # Step 3: Semantic similarity
    similarity = _calculate_semantic_similarity(
        skill, text, embedder
    )

    # Step 4: Apply threshold
    return similarity >= threshold, similarity


# Common skill names and their alternative representations.
SKILL_ALIASES: Dict[str, List[str]] = {

    # Programming languages
    "Java": ["Java programming"],
    "Python": ["Python programming"],
    "JavaScript": ["JS", "ECMAScript"],
    "TypeScript": ["TS"],
    "C++": ["CPP"],
    "C#": ["C Sharp"],
    "Go": ["Golang"],

    # Backend development
    "Node.js": ["NodeJS", "Node JS"],
    "Express.js": ["ExpressJS", "Express"],
    "FastAPI": ["Fast API"],
    "Spring Boot": ["SpringBoot"],
    "REST APIs": ["REST API", "RESTful APIs", "RESTful API"],
    "API Development": ["API design", "REST API development"],

    # Frontend development
    "React.js": ["React", "ReactJS"],
    "Next.js": ["NextJS", "Next JS"],
    "Vue.js": ["Vue", "VueJS"],
    "Angular": ["AngularJS"],
    "HTML": ["HTML5"],
    "CSS": ["CSS3"],
    "Tailwind CSS": ["Tailwind"],

    # Databases
    "PostgreSQL": ["Postgres", "Postgre SQL"],
    "MySQL": ["My SQL"],
    "MongoDB": ["Mongo DB"],
    "Microsoft SQL Server": ["MS SQL", "MSSQL", "SQL Server"],
    "SQLite": ["SQLite3"],

    # AI / ML
    "Artificial Intelligence": ["AI"],
    "Machine Learning": ["ML"],
    "Deep Learning": ["DL"],
    "Natural Language Processing": ["NLP"],
    "Computer Vision": ["CV"],
    "Large Language Models (LLMs)": [
        "LLM",
        "LLMs",
        "Large Language Model"
    ],
    "Generative AI": ["GenAI", "Generative Artificial Intelligence"],
    "Retrieval Augmented Generation": [
        "RAG",
        "Retrieval-Augmented Generation"
    ],
    "Convolutional Neural Networks": ["CNN", "CNNs"],
    "Recurrent Neural Networks": ["RNN", "RNNs"],

    # AI / ML frameworks and libraries
    "PyTorch": ["Torch"],
    "TensorFlow": ["TF"],
    "Scikit-learn": ["Sklearn", "Scikit Learn"],
    "SentenceTransformers": [
        "Sentence Transformers",
        "Sentence Transformer"
    ],
    "Hugging Face": ["HuggingFace"],
    "OpenCV": ["Open CV"],
    "NumPy": ["Numpy"],
    "Pandas": ["Pandas library"],
    "Matplotlib": ["Matplotlib library"],

    # Cloud and DevOps
    "Amazon Web Services": ["AWS"],
    "Microsoft Azure": ["Azure"],
    "Google Cloud Platform": ["GCP", "Google Cloud"],
    "Docker": ["Docker containers"],
    "Kubernetes": ["K8s"],
    "Continuous Integration and Continuous Deployment": [
        "CI/CD",
        "CI CD"
    ],
    "GitHub Actions": ["Github workflow"],

    # Version control and tools
    "Git": ["Git version control"],
    "GitHub": ["Github"],
    "Visual Studio Code": ["VS Code", "VSCode"],
    "Jupyter Notebook": ["Jupyter Notebooks"],
    "Google Colab": ["Colab"],

    # Core computer science
    "Data Structures and Algorithms": [
        "DSA",
        "Data Structures & Algorithms"
    ],
    "Object Oriented Programming": [
        "OOP",
        "OOPs",
        "Object-Oriented Programming"
    ],
    "Database Management Systems": ["DBMS"],
    "Operating Systems": ["OS"],
    "Computer Networks": ["CN"],
    "Software Development Life Cycle": ["SDLC"],
}


def _normalize_skill_text(text: str) -> str:
    """
    Normalize text for consistent skill comparison.
    """

    text = text.lower().strip()

    # Normalize different dash characters
    text = re.sub(r"[-–—]", "-", text)

    # Normalize ampersand
    text = text.replace("&", " and ")

    # Remove punctuation while preserving letters, numbers,
    # plus signs and hash symbols used in technology names.
    text = re.sub(r"[^\w+#.]", " ", text)

    # Normalize repeated whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def _is_skill_mentioned(skill: str, text: str) -> bool:
    """
    Check whether a skill or its known aliases appear in text.

    Supports:
    - Exact matching
    - Case-insensitive matching
    - Bidirectional alias matching
    - Different punctuation and spacing
    - Complete phrase boundaries

    Returns:
        True: Skill or alias is mentioned.
        False: No matching mention is found.
    """

    # Step 1: Validate inputs
    if not isinstance(skill, str) or not skill.strip():
        return False

    if not isinstance(text, str) or not text.strip():
        return False

    # Step 2: Normalize the skill and resume text
    normalized_skill = _normalize_skill_text(skill)
    normalized_text = _normalize_skill_text(text)

    if not normalized_skill or not normalized_text:
        return False

    # Step 3: Start with the original skill
    terms = [skill]

    # Step 4: Find aliases in both directions
    for canonical_skill, alternative_names in SKILL_ALIASES.items():

        all_names = [canonical_skill] + alternative_names

        normalized_names = {
            _normalize_skill_text(name)
            for name in all_names
        }

        if normalized_skill in normalized_names:
            terms.extend(all_names)

    # Step 5: Remove duplicate terms after normalization
    unique_terms = {}

    for term in terms:
        normalized_term = _normalize_skill_text(term)

        if normalized_term:
            unique_terms[normalized_term] = normalized_term

    # Step 6: Check every possible representation
    for normalized_term in unique_terms.values():

        # Match complete words/phrases, not partial words.
        pattern = (
            r"(?<!\w)"
            + re.escape(normalized_term)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized_text):
            return True

    # Step 7: No matching representation found
    return False

def validate_skills_with_projects(
    skills: List[str],
    projects: List[Dict],
    experience_entries: List[Dict],
    embedder: SentenceTransformer,
    professional_summary: str = "",
    threshold: float = 0.6,
) -> Dict:

    # Step 1: Validate inputs
    if not isinstance(skills, list):
        skills = []

    if not isinstance(projects, list):
        projects = []

    if not isinstance(experience_entries, list):
        experience_entries = []

    if not isinstance(professional_summary, str):
        professional_summary = ""

    # Step 2: Clean and deduplicate skills
    cleaned_skills = []
    seen_skills = set()

    for skill in skills:
        if not isinstance(skill, str) or not skill.strip():
            continue

        skill = skill.strip()
        normalized_skill = _normalize_skill_text(skill)

        if normalized_skill and normalized_skill not in seen_skills:
            seen_skills.add(normalized_skill)
            cleaned_skills.append(skill)

    skills = cleaned_skills

    # Step 3: Handle empty skills
    if not skills:
        return {
            "validated_skills": [],
            "unvalidated_skills": [],
            "summary_mentioned_skills": [],
            "validation_percentage": 0.0,
            "skill_project_mapping": {},
            "validation_score": 0.0,
            "total_skills": 0,
            "validated_count": 0,
            "unvalidated_count": 0,
        }

    # Step 4: Initialize result containers
    validated_skills = []
    unvalidated_skills = []
    summary_mentioned_skills = []
    skill_project_mapping = {}

    # Step 5: Prepare valid project and experience entries
    valid_projects = [
        project for project in projects
        if isinstance(project, dict)
    ]

    valid_experiences = [
        experience for experience in experience_entries
        if isinstance(experience, dict)
    ]

    # Step 6: Validate each skill
    for skill in skills:

        matching_evidence = []
        max_similarity = 0.0

        # Check professional summary separately
        summary_match = _is_skill_mentioned(
            skill,
            professional_summary
        )

        if summary_match:
            summary_mentioned_skills.append(skill)

        # Step 7: Check project evidence
        for project in valid_projects:

            project_title = project.get("title") or "Untitled Project"

            if not isinstance(project_title, str):
                project_title = "Untitled Project"

            technologies = project.get("technologies", [])

            if not isinstance(technologies, list):
                technologies = []

            technologies = [
                tech.strip()
                for tech in technologies
                if isinstance(tech, str) and tech.strip()
            ]

            project_description = project.get("description", "")

            if not isinstance(project_description, str):
                project_description = ""

            # Structured technology matching
            exact_technology_match = any(
                _is_skill_mentioned(skill, technology)
                for technology in technologies
            )

            # Prepare evidence text
            project_text = " ".join([
                project_description,
                " ".join(technologies)
            ]).strip()

            matched = exact_technology_match
            similarity = 1.0 if exact_technology_match else 0.0

            # Exact / alias matching in description
            if not matched and project_text:
                if _is_skill_mentioned(skill, project_text):
                    matched = True
                    similarity = 1.0

            # Semantic matching only if exact matching fails
            if not matched and project_text:
                semantic_match, semantic_similarity = _skill_matches(
                    skill,
                    project_text,
                    embedder,
                    threshold
                )

                similarity = semantic_similarity

                if semantic_match:
                    matched = True

            max_similarity = max(max_similarity, similarity)

            if matched:
                matching_evidence.append({
                    "type": "project",
                    "name": project_title,
                    "similarity": round(similarity, 4),
                })

        # Step 8: Check each experience entry separately
        for experience in valid_experiences:

            job_title = experience.get("job_title") or "Work Experience"

            if not isinstance(job_title, str):
                job_title = "Work Experience"

            company = experience.get("company") or ""

            if not isinstance(company, str):
                company = ""

            description = experience.get("description", "")

            if not isinstance(description, str):
                description = ""

            technologies = experience.get("technologies", [])

            if not isinstance(technologies, list):
                technologies = []

            technologies = [
                tech.strip()
                for tech in technologies
                if isinstance(tech, str) and tech.strip()
            ]

            # Evidence must come from actual responsibilities
            # or explicitly listed technologies.
            experience_text = " ".join([
                description,
                " ".join(technologies)
            ]).strip()

            exact_technology_match = any(
                _is_skill_mentioned(skill, technology)
                for technology in technologies
            )

            matched = exact_technology_match
            similarity = 1.0 if exact_technology_match else 0.0

            if not matched and experience_text:
                if _is_skill_mentioned(skill, experience_text):
                    matched = True
                    similarity = 1.0

            if not matched and experience_text:
                semantic_match, semantic_similarity = _skill_matches(
                    skill,
                    experience_text,
                    embedder,
                    threshold
                )

                similarity = semantic_similarity

                if semantic_match:
                    matched = True

            max_similarity = max(max_similarity, similarity)

            if matched:
                evidence_name = (
                    f"{job_title} at {company}"
                    if company else job_title
                )

                matching_evidence.append({
                    "type": "experience",
                    "name": evidence_name,
                    "similarity": round(similarity, 4),
                })

        # Step 9: Classify the skill
        if matching_evidence:

            validated_skills.append({
                "skill": skill,
                "evidence": matching_evidence,
                "similarity": round(max_similarity, 4),
            })

            skill_project_mapping[skill] = matching_evidence

        else:

            mentioned_in = ["Skills Section"]

            if summary_match:
                mentioned_in.append("Professional Summary")

            unvalidated_skills.append({
                "skill": skill,
                "mentioned_in": mentioned_in,
                "reason": (
                    "This skill is mentioned in the resume, "
                    "but no supporting project or work experience "
                    "evidence was found."
                ),
                "recommendation": (
                    f"Add a relevant project or describe genuine "
                    f"work experience demonstrating how you used "
                    f"{skill}. Include your responsibilities and "
                    f"the work you completed."
                ),
            })

            skill_project_mapping[skill] = []

    # Step 10: Calculate validation percentage
    total_skills = len(skills)
    validated_count = len(validated_skills)
    unvalidated_count = len(unvalidated_skills)

    validation_percentage = (
        validated_count / total_skills
    ) * 100

    # Step 11: Calculate validation score (0–15)
    validation_score = (
        validation_percentage / 100
    ) * 15.0

    # Step 12: Return results
    return {
        "validated_skills": validated_skills,
        "unvalidated_skills": unvalidated_skills,
        "summary_mentioned_skills": summary_mentioned_skills,
        "validation_percentage": round(validation_percentage, 2),
        "skill_project_mapping": skill_project_mapping,
        "validation_score": round(validation_score, 2),
        "total_skills": total_skills,
        "validated_count": validated_count,
        "unvalidated_count": unvalidated_count,
    }



def _calc_formatting_score(
    parsed_resume: Dict[str, Any],
    text: str
) -> float:
    """
    Evaluate resume structure and organization.
    Maximum score: 20 points.
    """

    if not isinstance(parsed_resume, dict) or not isinstance(text, str):
        return 0.0

    score = 0.0

    # Extract sections from the parsed resume
    experience = parsed_resume.get("experience", [])
    education = parsed_resume.get("education", [])
    skills = parsed_resume.get("skills", [])
    projects = parsed_resume.get("projects", [])
    certifications = parsed_resume.get("certifications", [])
    summary = parsed_resume.get("professional_summary", "")

    # 1. Important section completeness (7 points)
    if isinstance(experience, list) and experience:
        score += 2

    if isinstance(education, list) and education:
        score += 1

    if isinstance(skills, list) and skills:
        score += 1

    if isinstance(projects, list) and projects:
        score += 1

    if isinstance(certifications, list) and certifications:
        score+= 1

    if isinstance(summary, str) and len(summary.strip()) > 30:
        score += 1

    # 2. Standard section headings (4 points)
    headings = [
        "experience",
        "education",
        "skills",
        "projects",
        "professional summary",
        "certifications"
    ]

    found_headings = sum(
        1 for heading in headings
        if re.search(
            rf"(?im)^\s*{re.escape(heading)}\s*:?\s*$",
            text
        )
    )

    score += min(found_headings, 4) * 0.67

    # 3. Bullet-point organization (4 points)
    lines = text.splitlines()

    bullet_lines = sum(
        1 for line in lines
        if re.match(r"^\s*(?:[-*•▪]|\d+[.)])\s+", line)
    )

    if bullet_lines >= 5:
        score += 4
    elif bullet_lines >= 3:
        score += 3
    elif bullet_lines >= 1:
        score += 1.5

    # 4. Basic document organization (3 points)
    non_empty_lines = [line.strip() for line in lines if line.strip()]

    if len(non_empty_lines) >= 10:
        score += 1

    if found_headings >= 3:
        score += 1

    if bullet_lines > 0:
        score += 1

    # 5. Summary completeness (2 points)
    if isinstance(summary, str) and len(summary.strip()) >= 50:
        score += 2
    elif isinstance(summary, str) and len(summary.strip()) > 0:
        score += 1

    # Keep score within the range 0–20
    return round(min(max(score, 0.0), 20.0), 2)


def _calc_keywords_score(
        parsed_resume: Dict[str, Any],
        projects: List[Dict],
        jd_analysis:Optional[Dict[str, Any]] = None
     )->float:
    if not isinstance(parsed_resume, dict):
        return 0.0

    if not isinstance(projects, list):
        projects = []

    skills=parsed_resume.get("skills",[])
    keywords=parsed_resume.get("keywords",[])
    technologies = []
    for project in projects:
        if isinstance(project, dict):
            project_technologies = project.get("technologies", [])


            if isinstance(project_technologies, list):
                technologies.extend(project_technologies)
    matched_keywords=[]
    missing_keywords=[]

    if isinstance  (jd_analysis,dict):
        matched_keywords = jd_analysis.get("matched_keywords", [])
        missing_keywords = jd_analysis.get("missing_keywords", [])

    if not isinstance(matched_keywords, list):
        matched_keywords = []
    else:
        matched_keywords = [word for word in matched_keywords if isinstance(word, str) and word.strip()]

    if not isinstance(missing_keywords, list):
        missing_keywords = []
    else:
        missing_keywords = [word for word in missing_keywords if isinstance(word, str) and word.strip()]

    total_keywords = len(matched_keywords) + len(missing_keywords)

    if total_keywords == 0:
        return 0.0

    score = (len(matched_keywords) / total_keywords) * 25

    return round(score, 2)


def _calc_content_score(
    parsed_resume: Dict[str, Any]
) -> float:

    if not isinstance(parsed_resume, dict):
        return 0.0

    summary = parsed_resume.get("professional_summary", "")
    experience = parsed_resume.get("experience", [])
    projects = parsed_resume.get("projects", [])
    education = parsed_resume.get("education", [])
    action_verbs = parsed_resume.get("action_verbs", [])

    if not isinstance(summary, str):
        summary = ""
    if not isinstance(experience, list):
        experience = []
    if not isinstance(projects, list):
        projects = []
    if not isinstance(education, list):
        education = []
    score = 0.0

    strong_verbs = [
        "developed",
        "implemented",
        "designed",
        "created",
        "optimized",
        "automated",
        "managed",
        "improved",
        "built",
        "analyzed",
        "engineered",
        "led"
    ]
    if not isinstance(action_verbs, list):
        action_verbs = []

    matched_verbs=[]
    for verb in action_verbs:
        if isinstance(verb, str) and verb.lower() in strong_verbs:
            matched_verbs.append(verb.lower())
    matched_verbs = set(matched_verbs)

    matched_count=len(matched_verbs)
    if matched_count >=8:
        score +=8
    elif matched_count >=6:
        score +=6

    elif matched_count >= 4:
        score +=4

    elif matched_count >= 2:
        score +=2

    else:
        score +=0


    # Extract resume information

# Store all descriptions
    content = []

# Add professional summary
    if isinstance(summary, str) and summary.strip():
        content.append(summary)

# Add project descriptions
    for project in projects:
        if isinstance(project, dict):
            description = project.get("description", "")
            if isinstance(description, str) and description.strip():
                content.append(description)

# Add experience descriptions
    for exp in experience:
        if isinstance(exp, dict):
            description = exp.get("description", "")
            if isinstance(description, str) and description.strip():
                content.append(description)

# Combine everything into one string
    combined_text = " ".join(content)

    numbers = re.findall(
    r"\b\d+(?:\.\d+)?%?\b",
    combined_text

    )
    achievement_count = len(numbers)

    if achievement_count >= 5:
        score += 10
    elif achievement_count == 4:
        score += 8
    elif achievement_count == 3:
        score += 6
    elif achievement_count == 2:
        score += 4
    elif achievement_count == 1:
        score += 2

    if isinstance(summary, str) and len(summary.strip()) >=50:
        score +=1
    if not isinstance(projects, list):
        projects=[]
    valid_projects =0
    if isinstance(projects,list):
        for project in projects:
            if isinstance (project, dict):
                description=project.get("description","")

                if isinstance(description,str) and len(description.strip())>=30:
                    valid_projects +=1
    if valid_projects >=2:
        score +=2

    elif valid_projects ==1:
        score +=1
    if not isinstance(experience, list):
        experience=[]
    valid_experience=0
    if isinstance(experience,list):
        for exp in experience:
            if isinstance(exp,dict):
                description=exp.get("description","")

                if isinstance(description,str) and len(description.strip()) >=30:
                    valid_experience +=1

    if valid_experience >=2:
        score +=2
    elif valid_experience ==1:
        score +=1

    certifications = parsed_resume.get("certifications", [])
    if isinstance(certifications, list) and certifications:
        score +=1

    return round(min(25.0, max(0.0, score)), 2)
#4. SKILL VALIDATION SCORE

def _calc_skill_validation_score(
        validation_result:Dict[str,Any]
)-> float:
    if not isinstance(validation_result,dict):
        return 0.0

    score =validation_result.get("validation_score",0.0)
    try:
        score=float(score)
    except(ValueError,TypeError):
        return 0.0
    return round(min(15.0,max(0.0,score)),2)

            
#5. ATS COMPATIBILITY SCORE
def _calc_ats_compatibility_score(
    text: str,
    location_result: Dict,
    parsed_resume: Dict,
) -> float:

    if not isinstance(text, str):
        text = ""

    if not isinstance(location_result, dict):
        location_result = {}

    if not isinstance(parsed_resume, dict):
        parsed_resume = {}

    score = 30.0
    

    special_char = len(re.findall(r'[│┤├┼┴┬╔╗╚╝═║╠╣╦╩╬]', text))

    if special_char > 20:
        score -= 4.0
    elif special_char > 10:
        score -= 2.0

    experience = parsed_resume.get("experience", [])
    education = parsed_resume.get("education", [])

    experience_entries = [
        exp for exp in experience if isinstance(exp, dict)
    ] if isinstance(experience, list) else []

    education_entries = [
        edu for edu in education if isinstance(edu, dict)
    ] if isinstance(education, list) else []

    resume_skills = parsed_resume.get('skills', [])
    if not isinstance(resume_skills, list):
        resume_skills = []
    skill_count = len(resume_skills)

    exp_description_len = sum(
        len(e.get('description')) if isinstance(e.get('description'), str) else 0
        for e in experience_entries
    )

    edu_description_len = sum(
        (len(e.get('degree')) if isinstance(e.get('degree'), str) else 0)
        + (len(e.get('institution')) if isinstance(e.get('institution'), str) else 0)
        for e in education_entries
    )

    short_section = sum([
        bool(experience_entries) and exp_description_len < 20,
        bool(education_entries) and edu_description_len < 20,
        bool(resume_skills) and skill_count < 2,
    ])

    if short_section >= 2:
        score -= 4.0
    elif short_section >= 1:
        score -= 2.0

    if experience_entries and skill_count > 5:
        score += 5.0

    return min(30.0, max(0.0, score))


#Score aggregation and final interpretation

def calculate_overall_score(
    text: str,
    parsed_resume: Dict,
    skills: List[str],
    keywords: List[str],
    action_verbs: List[str],
    skill_validation_results: Dict,
    grammar_results: Dict,
    location_results: Dict,
    jd_keywords: Optional[List[str]] = None,
    experience_months: int = 0,
    jd_analysis: Optional[Dict] = None,
) -> Dict:

    # 1. Validate inputs
    if not isinstance(parsed_resume, dict):
        parsed_resume = {}

    if not isinstance(skill_validation_results, dict):
        skill_validation_results = {}

    if not isinstance(grammar_results, dict):
        grammar_results = {}

    if not isinstance(location_results, dict):
        location_results = {}

    if not isinstance(text, str):
        text = ""

    # 2. Calculate individual component scores
    formatting_score = _calc_formatting_score(
        parsed_resume, text
    )

    keywords_score = _calc_keywords_score(
        parsed_resume,
        parsed_resume.get("projects", []),
        jd_analysis
    )

    content_score = _calc_content_score(parsed_resume)

    ats_compatibility_score = _calc_ats_compatibility_score(
        text, location_results, parsed_resume
    )

    skill_validation_score = _calc_skill_validation_score(
        skill_validation_results
    )

    # 3. Calculate weighted overall score
    score = (
        (formatting_score / 20.0) * 20 +
        (keywords_score / 25.0) * 25 +
        (content_score / 25.0) * 25 +
        (ats_compatibility_score / 30.0) * 30
    )

    # 4. Collect diagnostic information
    penalties = {}
    bonuses = {}

    grammar_errors = grammar_results.get("total_errors", 0)

    if grammar_errors:
        penalties["grammar_errors"] = grammar_errors

    location_penalty = location_results.get(
        "penalty_applied", 0.0
    )

    if location_penalty:
        penalties["location_privacy"] = location_penalty

    validation_pct = skill_validation_results.get(
        "validation_percentage", 0.0
    )

    if validation_pct >= 0.9:
        bonuses["excellent_skill_validation"] = True
    elif validation_pct >= 0.8:
        bonuses["good_skill_validation"] = True

    # 5. Generate final interpretation
    overall_score = round(
        min(100.0, max(0.0, score)), 2
    )

    interpretation = _generate_score_interpretation(
        overall_score
    )

    # 6. Return complete scoring report
    return {
        "overall_score": overall_score,
        "formatting_score": round(formatting_score, 2),
        "keywords_score": round(keywords_score, 2),
        "content_score": round(content_score, 2),
        "ats_compatibility_score": round(
            ats_compatibility_score, 2
        ),
        "skill_validation_score": skill_validation_score,
        "overall_interpretation": interpretation,
        "penalties": penalties,
        "bonuses": bonuses
    }

#Overall score calculation and interpretation
def generate_strengths(
    formatting_score: float,
    keywords_score: float,
    content_score: float,
    ats_compatibility_score: float,
    skill_validation_results: Dict,
    jd_analysis: Optional[Dict] = None
) -> List[str]:

    strengths = []
    if not isinstance(skill_validation_results, dict):
        skill_validation_results = {}
    # 1. Formatting strength
    if formatting_score >= 16:
        strengths.append("Resume has good formatting and structure.")

    # 2. Keyword strength
    if keywords_score >= 18:
        strengths.append("Strong keyword alignment with the job requirements.")

    # 3. Content strength
    if content_score >= 18:
        strengths.append("Resume contains strong and informative content.")

    # 4. ATS compatibility strength
    if ats_compatibility_score >= 24:
        strengths.append("Resume has good ATS compatibility.")

    # 5. Skill validation strength
    validation_pct = skill_validation_results.get(
        "validation_percentage", 0.0
    )

    if validation_pct >= 0.8:
        strengths.append(
            "Technical skills are well supported by projects and experience."
        )

    # 6. JD matching strength
    if isinstance(jd_analysis, dict):
        matched = jd_analysis.get("matched_keywords", [])
        missing = jd_analysis.get("missing_keywords", [])
        if not isinstance(matched, list):
            matched = []

        if not isinstance(missing, list):
            missing=[]
        total = len(matched) + len(missing)

        if total > 0 and len(matched) / total >= 0.8:
            strengths.append(
                "Resume covers most of the job description keywords."
            )

    if not strengths:
        strengths.append(
            "There are opportunities to improve the overall resume."
        )

    return strengths
#Critical issues that could cause ATS rejection
def generate_critical_issues(
    formatting_score: float,
    keywords_score: float,
    content_score: float,
    ats_compatibility_score: float,
    skill_validation_results: Dict,
    jd_analysis: Optional[Dict] = None
) -> List[str]:
    issues=[]

    if not isinstance(skill_validation_results, dict):
        skill_validation_results = {}
    if formatting_score < 16:
        issues.append("poor formatting: Add clear section and bullet points")
    if keywords_score <18:
        issues.append("Insufficient keywords and skills")

    if content_score < 18:
        issues.append('poor content')
    if ats_compatibility_score < 24:
        issues.append("Low ATS compatibility: Review formatting and resume structure.")
    try:
        validation_pct=float(skill_validation_results.get("validation_percentage",0.0))
    except(ValueError,TypeError):
        validation_pct=0.0
    if validation_pct < 0.5:
        issues.append(
            "Many technical skills lack supporting project or experience evidence."
        )
    if isinstance(jd_analysis, dict):
        missing = jd_analysis.get("missing_keywords", [])
        if isinstance(missing, list):
            missing = [word for word in missing if isinstance(word, str)]
            if missing:
                issues.append(
                    f"Missing job-related keywords: {', '.join(missing)}"
                )

    return issues

#Actionable improvements to enhance ATS performance
def generate_improvements(
    formatting_score: float,
    keywords_score: float,
    content_score: float,
    ats_compatibility_score: float,
    skill_validation_results: Dict,
    jd_analysis: Optional[Dict] = None
) -> List[str]:

    improvements = []
    if not isinstance(skill_validation_results, dict):
        skill_validation_results = {}

    # 1. Formatting improvements
    if formatting_score < 16:
        improvements.append(
            "Use standard resume headings, consistent formatting, "
            "and clear bullet points."
        )

    # 2. Keyword improvements
    if keywords_score < 18:
        improvements.append(
            "Include relevant job description keywords naturally "
            "in your skills and experience sections."
        )

    # 3. Content improvements
    if content_score < 18:
        improvements.append(
            "Add detailed project descriptions, action verbs, "
            "and measurable achievements."
        )

    # 4. ATS compatibility improvements
    if ats_compatibility_score < 24:
        improvements.append(
            "Use a simple, ATS-friendly layout and ensure "
            "resume text is extracted correctly."
        )

    # 5. Skill validation improvements
    validation_pct = skill_validation_results.get(
        "validation_percentage", 0.0
    )

    if validation_pct < 0.8:
        improvements.append(
            "Support technical skills with relevant projects, "
            "practical experience, or certifications."
        )

    # 6. Missing JD keywords
    if isinstance(jd_analysis, dict):
        missing = jd_analysis.get("missing_keywords", [])
        if isinstance(missing, list):
            missing = [word for word in missing if isinstance(word, str) and word.strip()]
        else:
            missing = []

        if missing:
            improvements.append(
                "Consider adding relevant missing keywords: "
                + ", ".join(missing)
            )

    if not improvements:
        improvements.append(
            "Your resume is performing well. Continue updating "
            "it with relevant projects and achievements."
        )

    return improvements

#Interpretation of overall score
def _generate_score_interpretation(score: float) -> str:

    if score >= 85:
        return "Excellent - Your resume is well-optimized for ATS."

    elif score >= 70:
        return "Good - Your resume has a strong overall structure."

    elif score >= 50:
        return "Average - Your resume needs some improvements."

    else:
        return "Needs Improvement - Your resume requires significant changes."