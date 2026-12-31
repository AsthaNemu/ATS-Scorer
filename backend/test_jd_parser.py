
import asyncio
import json

from backend.services.groq_parser import parse_JD


sample_jd = """
Job Title: Python Backend Developer
Company: ABC Technologies

Job Description:
We are looking for a Python Backend Developer to build
scalable backend applications and REST APIs.

Requirements:
- Strong knowledge of Python
- Experience with FastAPI or Django
- Knowledge of REST APIs
- Understanding of SQL and PostgreSQL
- Knowledge of data structures and algorithms
- Familiarity with Git and GitHub

Preferred Skills:
- Docker
- AWS
- Redis
- Microservices architecture

Responsibilities:
- Develop and maintain backend APIs
- Design database schemas
- Write clean and optimized code
- Collaborate with frontend developers
"""


async def test_jd_parser():

    try:
        print("Sending job description to Groq...\n")

        parsed_jd = await parse_JD(sample_jd)

        print("========== JD PARSER TEST ==========")

        print(json.dumps(
            parsed_jd,
            indent=4,
            ensure_ascii=False
        ))

        print("\n========== TEST SUCCESSFUL ==========")

    except Exception as e:
        print("\n========== TEST FAILED ==========")
        print(type(e).__name__, ":", e)


if __name__ == "__main__":
    asyncio.run(test_jd_parser())
