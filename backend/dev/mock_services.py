"""
Local stand-ins for Supabase and Groq, for demos and tests only.

Implements just the endpoints the backend calls. Data lives in memory; the demo
also saves it to disk (see `open_store`) so accounts survive a restart. The "LLM" is a set of regex rules, so its extraction is much
cruder than the real Groq model.

Row-level security is deliberately NOT emulated: tests rely on that to prove
that the backend itself only returns the current user's rows.
"""

import hashlib
import io
import json
import re
import secrets
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from docx import Document
from fastapi import FastAPI, HTTPException, Request, Response

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo-password"

app = FastAPI(title="Mock Supabase + Groq")

users: dict[str, dict] = {}      # email -> {"id", "email", "salt", "password"}
tokens: dict[str, str] = {}      # access token -> email
refresh_tokens: dict[str, str] = {}
tables: dict[str, list[dict]] = {}
files: dict[str, bytes] = {}


# --------------------------------------------------
# Saving to disk (demo only; tests stay in memory)
# --------------------------------------------------

_store: Path | None = None


def open_store(folder: Path) -> None:
    """Load saved data from `folder` and keep saving changes there."""
    global _store
    _store = folder
    (folder / "files").mkdir(parents=True, exist_ok=True)
    state_file = folder / "state.json"
    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf-8"))
        users.update(state["users"])
        tokens.update(state["tokens"])
        refresh_tokens.update(state["refresh_tokens"])
        tables.update(state["tables"])
        for path in (folder / "files").rglob("*"):
            if path.is_file():
                files[path.relative_to(folder / "files").as_posix()] = path.read_bytes()


def save_store() -> None:
    if not _store:
        return
    root = _store / "files"
    for name, content in files.items():
        target = root / name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    for path in list(root.rglob("*")):
        if path.is_file() and path.relative_to(root).as_posix() not in files:
            path.unlink()
    # Write to a second file first so a crash can't leave half a file behind.
    temporary = _store / "state.json.tmp"
    temporary.write_text(json.dumps({
        "users": users, "tokens": tokens,
        "refresh_tokens": refresh_tokens, "tables": tables,
    }), encoding="utf-8")
    temporary.replace(_store / "state.json")


@app.middleware("http")
async def save_after_changes(request: Request, call_next):
    response = await call_next(request)
    if request.method != "GET" and response.status_code < 400:
        save_store()
    return response


# --------------------------------------------------
# Supabase Auth
# --------------------------------------------------

def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 100_000
    ).hex()


def create_user(email: str, password: str) -> dict:
    salt = secrets.token_hex(16)
    users[email] = {
        "id": str(uuid.uuid4()), "email": email,
        "salt": salt, "password": _hash(password, salt),
    }
    return users[email]


def _public(user):
    return {"id": user["id"], "email": user["email"]}


def _session(user):
    token, refresh_token = secrets.token_hex(32), secrets.token_hex(32)
    tokens[token] = user["email"]
    refresh_tokens[refresh_token] = user["email"]
    return {
        "access_token": token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": 3600,
        "user": _public(user),
    }


def _bearer(request: Request) -> str:
    return request.headers.get("authorization", "").removeprefix("Bearer ")


def _require_user(request: Request) -> dict:
    user = users.get(tokens.get(_bearer(request), ""))
    if not user:
        raise HTTPException(401, "invalid token")
    return user


@app.post("/auth/v1/signup")
async def signup(request: Request):
    body = await request.json()
    email = body["email"].lower()
    if email in users:
        return Response(
            json.dumps({"msg": "User already registered"}), status_code=422
        )
    return _session(create_user(email, body["password"]))


@app.post("/auth/v1/token")
async def login(request: Request):
    body = await request.json()

    if request.query_params.get("grant_type") == "refresh_token":
        # Each refresh token works once, as in Supabase.
        user = users.get(refresh_tokens.pop(body["refresh_token"], ""))
        if not user:
            raise HTTPException(400, "Invalid Refresh Token")
        return _session(user)

    user = users.get(body["email"].lower())
    if not user or user["password"] != _hash(body["password"], user["salt"]):
        raise HTTPException(400, "Invalid login credentials")
    return _session(user)


@app.get("/auth/v1/user")
async def current_user(request: Request):
    return _public(_require_user(request))


@app.post("/auth/v1/logout", status_code=204)
async def logout(request: Request):
    tokens.pop(_bearer(request), None)


# --------------------------------------------------
# Supabase REST (PostgREST)
# --------------------------------------------------

def _matches(row, params):
    return all(
        str(row.get(key)) == value.removeprefix("eq.")
        for key, value in params.items()
        if value.startswith("eq.")
    )


def _find(table, row_id):
    return next((r for r in tables.get(table, []) if r["id"] == row_id), None)


@app.api_route("/rest/v1/{table}", methods=["GET", "POST", "DELETE"])
async def rest(table: str, request: Request):
    _require_user(request)
    rows = tables.setdefault(table, [])

    if request.method == "POST":
        row = {"id": str(uuid.uuid4()), **(await request.json())}
        rows.append(row)
        return [row]

    found = [r for r in rows if _matches(r, request.query_params)]

    if request.method == "DELETE":
        tables[table] = [r for r in rows if r not in found]
        return found

    if request.query_params.get("order", "").endswith(".desc"):
        column = request.query_params["order"].split(".")[0]
        found.sort(key=lambda r: r.get(column) or "", reverse=True)

    if table == "analyses":
        found = [
            {
                **r,
                "saved_resumes": _find("saved_resumes", r.get("resume_id")),
                "job_descriptions": _find(
                    "job_descriptions", r.get("job_description_id")
                ),
            }
            for r in found
        ]
    return found


# --------------------------------------------------
# Supabase Storage
# --------------------------------------------------

@app.api_route(
    "/storage/v1/object/resumes/{path:path}", methods=["GET", "POST", "DELETE"]
)
async def storage(path: str, request: Request):
    _require_user(request)
    if request.method == "POST":
        files[path] = await request.body()
        return {"Key": f"resumes/{path}"}
    if path not in files:
        raise HTTPException(404, "Object not found")
    if request.method == "DELETE":
        del files[path]
        return {"message": "Successfully deleted"}
    return Response(files[path], media_type="application/octet-stream")


# --------------------------------------------------
# Groq chat completions
# --------------------------------------------------

SKILLS = """Python|Java|JavaScript|TypeScript|C++|C#|Go|Rust|SQL|PostgreSQL|MySQL|
MongoDB|Redis|FastAPI|Django|Flask|Spring Boot|React|Angular|Vue|Next.js|Node.js|
HTML|CSS|Tailwind|Docker|Kubernetes|AWS|Azure|GCP|Terraform|Git|GitHub|Linux|CI/CD|
REST APIs|GraphQL|Microservices|Machine Learning|Deep Learning|Computer Vision|
Natural Language Processing|PyTorch|TensorFlow|Pandas|NumPy|Scikit-learn|Spark|
Kafka|Airflow|Power BI|Tableau|Excel|Agile|Communication|Leadership"""
SKILLS = [s.strip() for s in SKILLS.replace("\n", "").split("|")]

VERBS = """developed implemented designed created optimized automated managed
improved built analyzed engineered led reduced delivered launched""".split()

HEADINGS = {
    "professional summary": "summary", "summary": "summary", "profile": "summary",
    "objective": "summary", "skills": "skills", "technical skills": "skills",
    "experience": "experience", "work experience": "experience",
    "professional experience": "experience", "projects": "projects",
    "education": "education", "certifications": "certifications",
}

BULLET = re.compile(r"^\s*(?:[-*•▪]|\d+[.)])\s+")


def _skills_in(text):
    return [
        s for s in SKILLS
        if re.search(rf"(?<![\w+#]){re.escape(s)}(?![\w+#])", text, re.I)
    ]


def _first(pattern, text):
    match = re.search(pattern, text, re.I)
    return match.group(0) if match else ""


def _sections(text):
    sections, current = {"header": []}, "header"
    for line in filter(None, (raw.strip() for raw in text.splitlines())):
        heading = HEADINGS.get(line.lower().rstrip(":"))
        if heading:
            current = heading
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return sections


def _entries(lines):
    """Group lines into (title, body): bullets belong to the title above."""
    entries = []
    for line in lines:
        if BULLET.match(line) and entries:
            entries[-1][1].append(BULLET.sub("", line))
        elif not BULLET.match(line):
            entries.append((line, []))
    return [(title, " ".join(body)) for title, body in entries]


def _months(title):
    match = re.search(r"((?:19|20)\d\d)\s*[-–—]\s*((?:19|20)\d\d|present|current)", title, re.I)
    if not match:
        return 0
    end = match.group(2)
    return max(0, (int(end) if end.isdigit() else date.today().year) - int(match.group(1))) * 12


def fake_parse_resume(text):
    sections = _sections(text)
    experience = []
    for title, body in _entries(sections.get("experience", [])):
        parts = [p.strip() for p in title.split("|")]
        experience.append({
            "job_title": parts[0],
            "company": parts[1] if len(parts) > 1 else "",
            "duration_months": _months(title),
            "description": body,
        })
    return {
        "name": (sections["header"] or [""])[0],
        "email": _first(r"[\w.+-]+@[\w-]+\.[\w.]+", text),
        "phone": _first(r"\+?\d[\d ()-]{8,}\d", text),
        "linkedin": _first(r"linkedin\.com/\S+", text),
        "github": _first(r"github\.com/\S+", text),
        "professional_summary": " ".join(sections.get("summary", [])),
        "skills": _skills_in(" ".join(sections.get("skills", [])) or text),
        "experience": experience,
        "education": [
            {"degree": line, "institution": "", "year": _first(r"(19|20)\d\d", line), "grade": ""}
            for line in sections.get("education", [])
        ],
        "certifications": [BULLET.sub("", c) for c in sections.get("certifications", [])],
        "projects": [
            {"title": title, "description": body, "technologies": _skills_in(title + " " + body)}
            for title, body in _entries(sections.get("projects", []))
        ],
        "action_verbs": [v for v in VERBS if re.search(rf"\b{v}\b", text, re.I)],
        "keywords": _skills_in(text),
    }


def fake_parse_jd(text):
    # Everything after "preferred" / "nice to have" counts as preferred.
    required, *preferred = re.split(r"preferred|nice to have", text, maxsplit=1, flags=re.I)
    required_skills = _skills_in(required)
    return {
        "job_title": text.strip().splitlines()[0][:100],
        "company": "",
        "description": text,
        "requirements": required,
        "required_skills": required_skills,
        "preferred_skills": [
            s for s in _skills_in(" ".join(preferred)) if s not in required_skills
        ],
        "keywords": _skills_in(text),
    }


@app.post("/openai/v1/chat/completions")
async def chat(request: Request):
    system, user = (m["content"] for m in (await request.json())["messages"])
    text = user.strip().split("\n\n", 1)[1]
    parse = fake_parse_jd if "job description analysis" in system else fake_parse_resume
    return {
        "id": "mock", "object": "chat.completion", "created": 0, "model": "mock",
        "choices": [{
            "index": 0,
            "finish_reason": "stop",
            "message": {"role": "assistant", "content": json.dumps(parse(text))},
        }],
    }


# --------------------------------------------------
# Sample data for the demo account
# --------------------------------------------------

SAMPLE_RESUME = """Jordan Sample
jordan.sample@example.com | +1 555 010 0199 | linkedin.com/in/jordan-sample | github.com/jordan-sample
Professional Summary
Backend developer with 4 years of experience building Python services and REST APIs for logistics and retail teams.
Skills
Python, FastAPI, SQL, PostgreSQL, Git, Docker, React, Linux, Pandas, Communication
Experience
Backend Developer | Northwind Logistics | 2024 - Present
- Developed FastAPI services handling 20000 requests per day, backed by PostgreSQL
- Optimized slow SQL queries and reduced report time by 45%
- Automated deployments with Docker on Linux servers
Junior Developer | Contoso Retail | 2022 - 2024
- Built Python scripts that cleaned sales data with Pandas
- Implemented REST APIs used by 3 internal teams
Projects
Inventory Tracker
- Designed a FastAPI and PostgreSQL app that tracks 500 products
Education
B.Tech in Computer Science, Example University, 2022
"""

SAMPLE_JD = """Python Backend Developer
We are looking for a backend developer to build and run our order platform.

Requirements:
- Strong Python and FastAPI
- PostgreSQL and SQL
- Docker, Git and REST APIs
- Experience with AWS

Preferred:
- Kubernetes, Redis, Kafka
"""


def make_docx(text: str) -> bytes:
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def seed():
    """Create the demo account, unless an earlier run saved it."""
    if DEMO_EMAIL in users:
        return
    user = create_user(DEMO_EMAIL, DEMO_PASSWORD)
    now = datetime.now(timezone.utc).isoformat()
    path = f"{user['id']}/sample.docx"
    files[path] = make_docx(SAMPLE_RESUME)
    tables.setdefault("saved_resumes", []).append({
        "id": str(uuid.uuid4()), "user_id": user["id"],
        "filename": "Jordan_Sample_Resume.docx", "storage_path": path, "uploaded_at": now,
    })
    tables.setdefault("job_descriptions", []).append({
        "id": str(uuid.uuid4()), "user_id": user["id"],
        "job_title": "Python Backend Developer", "company": "Example Co",
        "description": SAMPLE_JD, "created_at": now,
    })
    save_store()
