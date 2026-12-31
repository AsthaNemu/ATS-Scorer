import asyncio
import json
from pathlib import Path

from backend.services.resume_parser import extract_resume_content
from backend.services.groq_parser import parse_resume


async def test_groq_parser():

    resume_path = Path(
        "backend/sample_resume.pdf/RESUME_ASTHA NEMU_FRESHER.pdf"
    )

    if not resume_path.exists():
        print("Resume file not found!")
        return

    try:
        # Step 1: Read the resume
        from fastapi import UploadFile
        from io import BytesIO

        with open(resume_path, "rb") as f:
            file_bytes = f.read()

        upload_file = UploadFile(
            filename=resume_path.name,
            file=BytesIO(file_bytes)
        )

        # Step 2: Extract resume text
        resume_content = await extract_resume_content(upload_file)
        extracted_text = resume_content["extracted_text"]

        print("\nResume text extracted successfully.")
        print("Sending resume text to Groq...\n")

        # Step 3: Parse resume using Groq
        parsed_resume = await parse_resume(extracted_text)

        # Step 4: Display structured result
        print("========== GROQ PARSER TEST ==========")
        print(json.dumps(parsed_resume, indent=4, ensure_ascii=False))

        print("\n========== TEST SUCCESSFUL ==========")

    except Exception as e:
        print("\n========== TEST FAILED ==========")
        print(type(e).__name__, ":", e)


if __name__ == "__main__":
    asyncio.run(test_groq_parser())