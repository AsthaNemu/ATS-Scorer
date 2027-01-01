import json
import uuid

import httpx
import pytest

from backend.api.routes.auth import auth_error
from backend.dev import mock_services
from backend.dev.mock_services import SAMPLE_JD, SAMPLE_RESUME, files, make_docx
from backend.services import pdf_export


def upload(client, headers, name="resume.docx", content=None):
    if content is None:
        content = make_docx(SAMPLE_RESUME)
    return client.post(
        "/api/resume/upload", headers=headers, files={"file": (name, content)}
    )


def analyse(client, headers, **body):
    resume_id = upload(client, headers).json()["data"]["resume_id"]
    return client.post(
        "/api/analysis/run", headers=headers, json={"resume_id": resume_id, **body}
    )


# ---------------- Authentication ----------------

@pytest.mark.parametrize("method, path", [
    ("GET", "/api/resume/list"),
    ("POST", "/api/resume/upload"),
    ("DELETE", "/api/resume/x"),
    ("GET", "/api/resume/x/download"),
    ("POST", "/api/jd/analyze"),
    ("POST", "/api/jd/save"),
    ("GET", "/api/jd/list"),
    ("DELETE", "/api/jd/x"),
    ("POST", "/api/analysis/run"),
    ("POST", "/api/analysis/run/stream"),
    ("GET", "/api/history/list"),
    ("GET", "/api/history/x"),
    ("DELETE", "/api/history/x"),
    ("GET", "/api/history/x/report"),
    ("POST", "/api/auth/logout"),
])
def test_routes_require_login(client, method, path):
    assert client.request(method, path).status_code in (401, 403)
    bad_token = {"Authorization": "Bearer nope"}
    assert client.request(method, path, headers=bad_token).status_code == 401


def test_login_and_logout(client, alice):
    credentials = {"email": "alice@example.com", "password": "test-password"}
    response = client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}

    assert client.get("/api/resume/list", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/resume/list", headers=headers).status_code == 401


def test_login_rejects_wrong_password(client, alice):
    response = client.post(
        "/api/auth/login", json={"email": "alice@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401


def test_expired_session_can_be_renewed_once(client, alice):
    credentials = {"email": "alice@example.com", "password": "test-password"}
    session = client.post("/api/auth/login", json=credentials).json()
    renew = {"refresh_token": session["refresh_token"]}

    response = client.post("/api/auth/refresh", json=renew)
    assert response.status_code == 200
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    assert client.get("/api/resume/list", headers=headers).status_code == 200

    assert client.post("/api/auth/refresh", json=renew).status_code == 401


def test_signup_with_an_existing_email(client, alice):
    response = client.post(
        "/api/auth/signup", json={"email": "ALICE@example.com", "password": "other-password"}
    )
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.parametrize("status, body, expected, text", [
    (400, {"error_code": "email_not_confirmed"}, 403, "confirm"),
    (400, {"error_code": "invalid_credentials"}, 401, "Invalid email or password"),
    (429, {"error_code": "over_request_rate_limit"}, 429, "Too many"),
    (502, None, 503, "unavailable"),
])
def test_login_errors_are_explained(status, body, expected, text):
    response = httpx.Response(status, json=body) if body else httpx.Response(status, text="<html>")
    error = auth_error(response, "Invalid email or password.", 401)
    assert error.status_code == expected
    assert text in error.detail


def test_demo_data_survives_a_restart(client, alice, tmp_path, monkeypatch):
    monkeypatch.setattr(mock_services, "_store", None)
    mock_services.open_store(tmp_path)
    content = make_docx(SAMPLE_RESUME)
    resume_id = upload(client, alice, content=content).json()["data"]["resume_id"]
    assert "test-password" not in (tmp_path / "state.json").read_text()

    for store in (mock_services.users, mock_services.tokens, mock_services.tables, files):
        store.clear()
    mock_services.open_store(tmp_path)

    credentials = {"email": "alice@example.com", "password": "test-password"}
    assert client.post("/api/auth/login", json=credentials).status_code == 200
    url = f"/api/resume/{resume_id}"
    assert client.get(f"{url}/download", headers=alice).content == content

    assert client.delete(url, headers=alice).status_code == 200
    assert not [p for p in (tmp_path / "files").rglob("*") if p.is_file()]


# ---------------- Resumes ----------------

def test_upload_list_download_delete(client, alice):
    content = make_docx(SAMPLE_RESUME)
    response = upload(client, alice, "Résumé – final.docx", content)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert "FastAPI" in data["extracted_text"]

    listed = client.get("/api/resume/list", headers=alice).json()["data"]
    assert [r["id"] for r in listed] == [data["resume_id"]]

    url = f"/api/resume/{data['resume_id']}"
    assert client.get(f"{url}/download", headers=alice).content == content

    assert client.delete(url, headers=alice).status_code == 200
    assert files == {}
    assert client.delete(url, headers=alice).status_code == 404


@pytest.mark.parametrize("name, content, status", [
    ("resume.txt", b"plain text", 400),
    ("resume.pdf", b"not really a pdf", 400),
    ("resume.pdf", make_docx("docx renamed to pdf"), 400),
    ("resume.docx", b"%PDF-1.4", 400),
    ("resume.pdf", b"", 400),
    ("resume.pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024), 413),
])
def test_upload_rejects_bad_files(client, alice, name, content, status):
    assert upload(client, alice, name, content).status_code == status


# ---------------- Job descriptions ----------------

def test_job_description_lifecycle(client, alice, bob):
    response = client.post("/api/jd/save", headers=alice, json={
        "job_title": "Backend Developer", "company": "Acme", "description": SAMPLE_JD,
    })
    assert response.status_code == 200, response.text
    url = f"/api/jd/{response.json()['job_description_id']}"

    listed = client.get("/api/jd/list", headers=alice).json()["data"]
    assert [jd["job_title"] for jd in listed] == ["Backend Developer"]
    assert client.get("/api/jd/list", headers=bob).json()["data"] == []

    assert client.delete(url, headers=bob).status_code == 404
    assert client.delete(url, headers=alice).status_code == 200
    assert client.delete(url, headers=alice).status_code == 404


def test_blank_job_description_is_rejected(client, alice):
    response = client.post(
        "/api/jd/save", headers=alice, json={"job_title": "  ", "description": "text"}
    )
    assert response.status_code == 400


def test_analyze_job_description(client, alice):
    response = client.post(
        "/api/jd/analyze", headers=alice, json={"job_description": SAMPLE_JD}
    )
    data = response.json()["data"]
    assert "FastAPI" in data["required_skills"]
    assert "Kubernetes" in data["preferred_skills"]


# ---------------- Analysis and history ----------------

def test_analysis_with_saved_job_description(client, alice):
    jd_id = client.post("/api/jd/save", headers=alice, json={
        "job_title": "Backend Developer", "company": "Acme", "description": SAMPLE_JD,
    }).json()["job_description_id"]

    response = analyse(client, alice, job_description_id=jd_id)
    assert response.status_code == 200, response.text
    body = response.json()
    analysis = body["analysis"]

    parts = analysis["component_scores"]
    assert analysis["ats_score"] == pytest.approx(
        parts["formatting"] + parts["keywords"] + parts["content"] + parts["ats_compatibility"]
    )
    assert "Kubernetes" in analysis["missing_keywords"]
    assert "Python" in analysis["matched_keywords"]

    history = client.get("/api/history/list", headers=alice).json()["history"]
    assert history[0]["id"] == body["analysis_id"]
    assert history[0]["job_title"] == "Backend Developer"

    saved = client.get(f"/api/history/{body['analysis_id']}", headers=alice).json()
    assert saved["analysis"]["analysis_result"]["ats_score"] == analysis["ats_score"]


NEW_JOB = {"job_title": "Data Engineer", "company": "Acme", "job_description": SAMPLE_JD}


def test_new_job_description_is_saved_with_the_analysis(client, alice):
    jd_id = analyse(client, alice, **NEW_JOB).json()["job_description_id"]

    jobs = client.get("/api/jd/list", headers=alice).json()["data"]
    assert [(j["id"], j["job_title"]) for j in jobs] == [(jd_id, "Data Engineer")]
    history = client.get("/api/history/list", headers=alice).json()["history"]
    assert history[0]["job_title"] == "Data Engineer"

    for field in ("job_title", "company"):
        assert analyse(client, alice, **{**NEW_JOB, field: " "}).status_code == 400


def stream(client, headers, **body):
    response = client.post("/api/analysis/run/stream", headers=headers, json=body)
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


def test_streamed_analysis_reports_each_step(client, alice):
    resume_id = upload(client, alice).json()["data"]["resume_id"]

    *progress, last = stream(client, alice, resume_id=resume_id, **NEW_JOB)
    assert [e["step"] for e in progress] == ["read", "parse", "evidence", "job", "score", "save"]
    assert last["type"] == "result"
    url = f"/api/history/{last['analysis_id']}"
    assert client.get(url, headers=alice).status_code == 200

    *progress, last = stream(client, alice, resume_id=resume_id)
    assert "job" not in [e["step"] for e in progress]


def test_streamed_analysis_reports_errors(client, alice):
    events = stream(client, alice, resume_id=str(uuid.uuid4()))
    assert events == [{"type": "error", "detail": "Resume not found."}]


def test_analysis_without_job_description(client, alice):
    response = analyse(client, alice)
    assert response.status_code == 200, response.text
    assert response.json()["analysis"]["jd_match_analysis"] is None


def test_analysis_input_errors(client, alice):
    both = analyse(client, alice, job_description="x", job_description_id="y")
    assert both.status_code == 400
    assert analyse(client, alice, job_description="  ").status_code == 400
    assert analyse(client, alice, job_description_id=str(uuid.uuid4())).status_code == 404
    missing = client.post(
        "/api/analysis/run", headers=alice, json={"resume_id": str(uuid.uuid4())}
    )
    assert missing.status_code == 404


def test_users_cannot_reach_each_others_data(client, alice, bob):
    body = analyse(client, alice).json()
    analysis = f"/api/history/{body['analysis_id']}"
    resume = f"/api/resume/{body['resume_id']}"

    assert client.get(analysis, headers=bob).status_code == 404
    assert client.get(f"{analysis}/report", headers=bob).status_code == 404
    assert client.delete(analysis, headers=bob).status_code == 404
    assert client.get(f"{resume}/download", headers=bob).status_code == 404
    assert client.delete(resume, headers=bob).status_code == 404
    assert client.get("/api/history/list", headers=bob).json()["total"] == 0

    assert client.get(analysis, headers=alice).status_code == 200
    assert client.delete(analysis, headers=alice).status_code == 200
    assert client.delete(analysis, headers=alice).status_code == 404


# ---------------- PDF report ----------------

def test_report_says_so_when_pdf_libraries_are_missing(client, alice, monkeypatch):
    def unavailable():
        raise pdf_export.PDFUnavailableError("PDF export is unavailable")

    monkeypatch.setattr(pdf_export, "_load_weasyprint", unavailable)
    analysis_id = analyse(client, alice).json()["analysis_id"]
    response = client.get(f"/api/history/{analysis_id}/report", headers=alice)
    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"]


def test_report_is_a_pdf(client, alice):
    try:
        pdf_export._load_weasyprint()
    except pdf_export.PDFUnavailableError:
        pytest.skip("Pango is not installed on this machine")

    analysis_id = analyse(client, alice, **NEW_JOB).json()["analysis_id"]
    response = client.get(f"/api/history/{analysis_id}/report", headers=alice)
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")


# ---------------- Serving the built frontend ----------------

def test_frontend_is_served_without_hiding_the_api(client, tmp_path, monkeypatch):
    site = tmp_path / "dist"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<title>site</title>")
    (site / "assets" / "app.js").write_text("run()")
    (tmp_path / "secret.txt").write_text("private")
    monkeypatch.setattr("backend.main.FRONTEND_DIR", site)

    assert "site" in client.get("/").text
    assert "site" in client.get("/history").text
    assert client.get("/assets/app.js").text == "run()"
    assert client.get("/assets/missing.js").status_code == 404
    assert client.get("/api/missing").status_code == 404
    assert client.get("/api/status").json()["status"] == "ok"
    assert "private" not in client.get("/%2e%2e/secret.txt").text
