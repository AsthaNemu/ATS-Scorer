import pytest

from backend.dev.mock_services import SAMPLE_JD, SAMPLE_RESUME, fake_parse_jd, fake_parse_resume, make_docx
from backend.services.ats_scoring import _is_skill_mentioned
from backend.services.groq_parser import _try_parse_json, _validate_resume_result
from backend.services.jd_matcher import compare_with_jd
from backend.services.report_generator import generate_html_reports
from backend.services.resume_parser import detect_file_extension
from backend.tests.fakes import FakeEmbedder


@pytest.mark.parametrize("skill, expected", [
    ("Python", True),
    ("REST APIs", True),
    ("Large Language Models (LLMs)", True),
    ("JavaScript", False),
    ("Node.js", False),
])
def test_skill_mentions(skill, expected):
    summary = "Skilled in Python and Java, building REST APIs and LLMs."
    assert bool(_is_skill_mentioned(skill, summary)) is expected


@pytest.mark.parametrize("content, expected", [
    (b"%PDF-1.7 ...", ".pdf"),
    (make_docx("hello"), ".docx"),
    (b"PK\x03\x04 broken zip", ""),
    (b"plain text", ""),
])
def test_detect_file_extension(content, expected):
    assert detect_file_extension(content) == expected


def test_json_is_parsed_out_of_a_code_fence():
    assert _try_parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    with pytest.raises(ValueError):
        _try_parse_json("no json here")


def test_malformed_llm_output_is_normalised():
    result = _validate_resume_result({
        "skills": ["Python ", 3, ""],
        "experience": [{"job_title": "Dev", "duration_months": "abc"}, "junk"],
        "projects": None,
    })
    assert result["skills"] == ["Python"]
    assert result["experience"][0]["duration_months"] == 0
    assert result["projects"] == []


def test_job_description_match():
    result = compare_with_jd(
        resume_data=fake_parse_resume(SAMPLE_RESUME),
        jd_data=fake_parse_jd(SAMPLE_JD),
        embedder=FakeEmbedder(),
    )
    assert "FastAPI" in result["matched_required_skills"]
    assert "AWS" in result["missing_required_skills"]
    assert 0 < result["match_percentage"] < 100


def test_report_escapes_resume_content():
    reports = generate_html_reports({
        "ats_score": 50, "strengths": ["<script>alert(1)</script>"],
    })
    assert set(reports) == {"summary", "skill_report", "jd_report", "recommendations"}
    assert not any("<script>alert" in html for html in reports.values())
