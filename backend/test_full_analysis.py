

import asyncio
from pathlib import Path
from io import BytesIO

from fastapi import UploadFile

from backend.models.model_loader import load_all_models
from backend.orchestration.resume_analyzer import analyze_full_resume
from backend.services.resume_parser import extract_resume_content
from backend.services.ats_scoring import _is_skill_mentioned
from backend.services.resume_parser import (
    extract_text_with_pypdf2
)


def test_alias_matching():

    test_summary = """
    Computer Science and Engineering undergraduate specializing
    in Artificial Intelligence and Machine Learning, with hands-on
    experience in developing AI-powered applications using Deep
    Learning, Computer Vision, LLMs, and REST APIs.
    Skilled in Python, Java, PyTorch, and FastAPI, with strong
    problem-solving abilities and a solid foundation in
    Data Structures and Algorithms.
    """

    test_skills = [
        "Python",
        "Java",
        "FastAPI",
        "Deep Learning",
        "Computer Vision",
        "REST APIs",
        "PyTorch",
        "Machine Learning",
        "Large Language Models (LLMs)",
        "Data Structures & Algorithms",
        "Natural Language Processing",
        "JavaScript",
        "Node.js",
    ]

    print("\n========== ALIAS MATCHING TEST ==========")

    for skill in test_skills:
        result = _is_skill_mentioned(skill, test_summary)
        print(f"{skill}: {result}")


async def main():

    # 1. Load resume file
    resume_path = Path(
        "backend/sample_resume.pdf/RESUME_ASTHA NEMU_FRESHER.pdf"
    )

    print("\nLoading resume...")

    with open(resume_path, "rb") as file:
        file_bytes = file.read()

    upload_file = UploadFile(
        filename=resume_path.name,
        file=BytesIO(file_bytes)
    )

    # 2. Extract resume text
    extraction_result = await extract_resume_content(upload_file)
    resume_text = extraction_result["extracted_text"]

    print("\n========== EXTRACTION DEBUG ==========")
    print("Extracted text type:", type(resume_text))
    print("Extracted text length:", len(resume_text))
    print("Original PDF size:", len(file_bytes), "bytes")
    print("Resume preview:", resume_text[:300])
    print("\n========== UPDATED PDF EXTRACTION ==========")
    print(resume_text[:1200])
    print("\n========== PYPDF2 FALLBACK TEST ==========")
    pypdf2_text = extract_text_with_pypdf2(file_bytes)
    print("Extracted characters:", len(pypdf2_text))
    print("Preview:", pypdf2_text[:500])

    print("Resume text extracted:", len(resume_text), "characters")

    # 3. Load ML models
    print("\nLoading ML models...")

    models = load_all_models()

    nlp = models["nlp"]
    embedder = models["embedder"]

    print("Models loaded successfully!")

    # 4. Run complete resume analysis
    print("\nStarting full resume analysis...")

    result = await analyze_full_resume(
        resume_text=resume_text,
        nlp=nlp,
        embedder=embedder,
        job_description=(
            "We are looking for a Python Backend Developer with "
            "experience in Python, FastAPI, REST APIs, SQL, "
            "PostgreSQL, Git and Docker."
        )
    )

    # 5. Display results
    print("\n========== ANALYSIS RESULTS ==========")

    print("\nATS Score:", result.get("ats_score"))

    print("\nComponent Scores:")
    print(result.get("component_scores"))

    print("\nStrengths:")
    print(result.get("strengths"))

    print("\nMissing Keywords:")
    print(result.get("missing_keywords"))

    print("\nIssues Summary:")
    print(result.get("issues_summary"))

    print("\nSkill Validation:")
    print(result.get("skill_validation_details"))

    print("\nFULL ANALYSIS COMPLETED!")


if __name__ == "__main__":

    # First, test alias matching independently
    test_alias_matching()

    # Then, run complete resume analysis
    asyncio.run(main())
