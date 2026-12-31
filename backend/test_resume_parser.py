
import asyncio
from pathlib import Path

from fastapi import UploadFile

from backend.services.resume_parser import extract_resume_content


async def test_resume_parser():

    # Change this path to your actual resume file.
    resume_path = Path("backend/sample_resume.pdf/Updated_Resume_ASTHANEMU.docx")

    if not resume_path.exists():
        print("Resume file not found!")
        return

    # Read resume file.
    with open(resume_path, "rb") as f:
        file_bytes = f.read()

    # Create an UploadFile object.
    upload_file = UploadFile(
        filename=resume_path.name,
        file=__import__("io").BytesIO(file_bytes)
    )

    try:

        # Call the resume parser.
        result = await extract_resume_content(upload_file)

        print("\n========== RESUME PARSER TEST ==========")

        print("\nFilename:")
        print(result["filename"])

        print("\nFile Type:")
        print(result["file_type"])

        print("\nExtracted Text:")
        print(result["extracted_text"])

        print("\nExtracted Hyperlinks:")
        print(result["hyperlinks"])

        print("\nText Length:")
        print(len(result["extracted_text"]))

        print("\nTEST SUCCESSFUL")

    except Exception as e:

        print("\nTEST FAILED")
        print(type(e).__name__, ":", e)


if __name__ == "__main__":
    asyncio.run(test_resume_parser())
