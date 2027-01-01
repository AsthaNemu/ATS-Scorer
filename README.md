# ATS Resume Analyzer

An AI-powered Applicant Tracking System (ATS) Resume Analyzer that evaluates resumes against job descriptions, identifies skill gaps, calculates ATS compatibility scores, and generates actionable recommendations to improve resumes.

## 1. Project Overview

ATS Resume Analyzer is designed to help job seekers understand how effectively their resumes match specific job requirements.

The application analyzes uploaded resumes using NLP, machine learning, and Large Language Models (LLMs). It evaluates resume content, extracts skills, compares keywords against job descriptions, identifies improvement areas, and generates detailed reports.

The long-term goal is to provide a complete platform with user authentication, resume management, job description management, AI-powered analysis, analysis history, and downloadable PDF reports.

## 2. Project Objectives

- Analyze resumes against specific job descriptions.
- Calculate ATS compatibility scores.
- Extract technical and professional skills.
- Identify missing and matching keywords.
- Evaluate resume formatting and content.
- Validate extracted skills using supporting resume evidence.
- Identify strengths and weaknesses.
- Generate AI-powered resume improvement recommendations.
- Compare resumes with job descriptions.
- Generate downloadable PDF analysis reports.
- Maintain user-specific resume and analysis history.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Backend language | Python |
| Backend framework | FastAPI |
| Database / Backend services | Supabase |
| API communication | REST API |
| AI/LLM integration | Groq API |
| NLP | spaCy |
| Semantic similarity | all-MiniLM-L6-v2 sentence model on ONNX Runtime |
| Text matching | RapidFuzz |
| Data validation | Pydantic |
| HTTP requests | HTTPX |
| PDF parsing | pdfplumber / PyPDF2 |
| PDF generation | WeasyPrint |
| Report templates | Jinja2 |
| Frontend | React (Vite) |

## 4. System Architecture

The backend follows a modular architecture.

```text
                    CLIENT / FRONTEND
                           |
                           v
                     FASTAPI SERVER
                           |
                           v
                    API ROUTES LAYER
                           |
          +----------------+----------------+
          |                |                |
        Auth             Resume             JD
        Routes           Routes           Routes
          |                |                |
          +----------------+----------------+
                           |
                           v
                   ORCHESTRATION LAYER
                    Resume Analyzer
                           |
          +----------------+----------------+
          |                |                |
     Resume Parsing    ATS Scoring      JD Matching
          |                |                |
          +----------------+----------------+
                           |
          +----------------+----------------+
          |                |                |
     Skill Validation  Feedback Engine  Recommendations
          |                |                |
          +----------------+----------------+
                           |
                           v
                    REPORT GENERATION
                           |
                    Jinja2 Templates
                           |
                     PDF Export
                           |
                           v
                    DATABASE LAYER
                           |
                        SUPABASE
```

## 5. Backend Folder Structure

Current tracked backend structure:

```text
ATS-Scorer/
│
├── .gitignore
├── README.md
├── requirements.txt
├── .env.example
├── pytest.ini
├── frontend/              React app
├── supabase/schema.sql    Tables, storage bucket and RLS policies
│
└── backend/
    │
    ├── main.py
    │
    ├── api/
    │   ├── __init__.py
    │   └── routes/
    │       ├── __init__.py
    │       ├── analysis.py
    │       ├── auth.py
    │       ├── history.py
    │       ├── jd.py
    │       └── resume.py
    │
    ├── core/
    │   ├── __init__.py
    │   ├── config.py
    │   └── security.py
    │
    ├── database/
    │   ├── __init__.py
    │   └── supabase.py
    │
    ├── models/
    │   ├── __init__.py
    │   └── model_loader.py
    │
    ├── orchestration/
    │   ├── __init__.py
    │   └── resume_analyzer.py
    │
    ├── schemas/
    │   └── schemas/
    │       └── schemas.py
    │
    ├── services/
    │   ├── __init__.py
    │   ├── ats_scoring.py
    │   ├── feedback_engine.py
    │   ├── groq_parser.py
    │   ├── jd_matcher.py
    │   ├── pdf_export.py
    │   ├── report_generator.py
    │   └── resume_parser.py
    │
    ├── templates/
    │   ├── action_items.html
    │   ├── jd_comparison.html
    │   ├── recommendations.html
    │   └── summary.html
    │
    ├── utils/
    │   ├── __init__.py
    │   ├── file_utils.py
    │   └── matching.py
    │
    ├── dev/               Demo mode: local stand-ins for Supabase and Groq
    └── tests/
```

**Note:** The schemas directory currently has a nested structure. It should be reviewed during backend cleanup.

## 6. Backend Module Responsibilities

### A. API Layer — `backend/api/routes/`

Responsible for receiving HTTP requests, validating inputs, invoking application logic, and returning API responses.

| File | Responsibility |
|---|---|
| `auth.py` | Authentication-related endpoints |
| `resume.py` | Resume upload and management endpoints |
| `jd.py` | Job description endpoints |
| `analysis.py` | Resume analysis endpoints |
| `history.py` | Analysis history endpoints |

### B. Core — `backend/core/`

Contains application-wide configuration and shared functionality.

- `config.py`: Environment configuration, application settings, API keys, and model settings.
- `security.py`: Authentication and security utilities.

### C. Database — `backend/database/`

Responsible for database communication.

- `supabase.py`: Supabase requests for analyses, resumes and job descriptions.

### D. Models — `backend/models/`

- `model_loader.py`: Loads and manages NLP and machine learning models.

### E. Orchestration — `backend/orchestration/`

- `resume_analyzer.py`: Coordinates the complete resume analysis workflow by invoking the required services and combining their results.

### F. Services — `backend/services/`

| File | Responsibility |
|---|---|
| `resume_parser.py` | Extracts text and information from resumes |
| `groq_parser.py` | Uses Groq LLM for structured resume information extraction |
| `ats_scoring.py` | Calculates ATS-related scores |
| `jd_matcher.py` | Compares resume content with job descriptions |
| `feedback_engine.py` | Generates resume feedback |
| `report_generator.py` | Prepares report data and renders report templates |
| `pdf_export.py` | Exports reports as PDF documents |

### G. Templates — `backend/templates/`

Jinja2 HTML templates used to generate analysis reports.

- `summary.html`: Overall analysis summary.
- `action_items.html`: Skill validation, issues, and improvement actions.
- `jd_comparison.html`: Job description matching details.
- `recommendations.html`: Resume improvement suggestions.

### H. Utilities — `backend/utils/`

- `file_utils.py`: File-related helper functions.
- `matching.py`: Reusable matching utilities.

## 7. Main Application Workflow

The intended end-to-end workflow is:

1. User registers or logs in.
2. User uploads a resume.
3. Backend validates the uploaded file.
4. Resume parser extracts text.
5. Structured resume information is extracted.
6. User provides or selects a job description.
7. NLP services extract skills and relevant keywords.
8. ATS scoring evaluates resume compatibility.
9. JD matching identifies matching and missing keywords.
10. Skill validation checks supporting resume evidence.
11. Feedback and recommendation services generate improvement suggestions.
12. Orchestration combines the analysis results.
13. Results are saved in Supabase.
14. Report generator prepares the report.
15. PDF export generates the downloadable report.
16. User can access previous analyses through history.

## 8. Core Analysis Features

### Resume Parsing
Extracts resume text and relevant information from supported document formats.

### ATS Scoring
Evaluates resume quality through multiple scoring components, including:

- Formatting
- Keywords
- Content
- ATS compatibility
- Skill validation

### Job Description Matching
Compares resume skills and keywords with job requirements and identifies gaps.

### Skill Validation
Evaluates extracted skills and whether supporting evidence is available in the resume.

### AI-Powered Feedback
Uses LLM-based processing to produce structured resume feedback and improvement suggestions.

### PDF Reports
Generates detailed reports containing scores, strengths, detected issues, skill validation, JD matching, and recommendations.

## 9. Database and Supabase

Supabase is used as the backend database and supporting service platform.

The database design should support:

- User profiles and authentication.
- Uploaded resume metadata.
- Job description records.
- Analysis records.
- Analysis results and scoring details.
- Analysis history.

The analysis repository should maintain user-specific access controls.

`supabase/schema.sql` creates the tables, storage bucket and Row Level Security policies for a new project.

**Important:** Developers must review the actual Supabase table definitions and Row Level Security (RLS) policies before making database changes.

## 10. Environment Configuration

Copy `.env.example` to `.env` in the project root and fill it in.

Example configuration:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_PUBLISHABLE_KEY=your_supabase_publishable_key
GROQ_API_KEY=your_groq_api_key
```

Additional configuration values should be added according to `backend/core/config.py`.

Never commit real API keys, database credentials, or other secrets to GitHub.

Use the Supabase **publishable** key, never the secret (service role) key.

## 11. Installation and Setup

### Prerequisites

- Node.js 20.19 or newer, for the frontend.
- Python 3.10 or a compatible version supported by the project dependencies.
- Git.
- Supabase account and project.
- Groq API key.
- Windows/Linux/macOS development environment.

### Step 1: Clone the repository

```bash
git clone https://github.com/AsthaNemu/ATS-Scorer.git
cd ATS-Scorer
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_md
```

PDF export also needs the Pango library. Everything else works without it.

- Linux: see the packages listed in `requirements.txt`.
- Windows: install [MSYS2](https://www.msys2.org/), run `pacman -S mingw-w64-ucrt-x86_64-pango` in its terminal, then set `WEASYPRINT_DLL_DIRECTORIES=C:\msys64\ucrt64\bin` in `.env`.

### Step 4: Configure environment variables

Copy `.env.example` to `.env` and add your Supabase and Groq credentials. For a new Supabase project, also run `supabase/schema.sql` in its SQL editor.

### Step 5: Run the backend

From the project root:

```bash
uvicorn backend.main:app --reload
```

### Step 6: Run the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### Demo mode (no accounts or keys)

To try the app without Supabase or Groq, run this instead of step 5:

```bash
python -m backend.dev.run_demo
```

Choose "Use the demo account" on the sign-in page. Resumes are read by simple rules instead of the AI model. Accounts and resumes are kept in the `.ats-scorer-demo` folder in your home directory; delete that folder to start fresh.

### Step 7: Access API documentation

Once the server starts:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### Deploying to Render

`render.yaml` and the `Dockerfile` deploy the API and the website as one free web service.

1. In a Supabase project, run `supabase/schema.sql` in the SQL editor.
2. In Render, choose **New > Blueprint**, connect this repository, and pick the branch.
3. Provide `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and `GROQ_API_KEY`. If Render does not ask for them, add them on the service's **Environment** page.
4. In Supabase, set the Auth **Site URL** to the Render address so confirmation links open the live site.

Free services sleep after 15 minutes without visitors and take a minute or more to wake up. Supabase's built-in email service only delivers to members of the Supabase organization, so public sign-ups need custom SMTP or email confirmation turned off.

## 12. Testing

Run the tests from the project root:

```bash
pytest
```

They run the real API against local stand-ins for Supabase, Groq and the embedding model, so they need no keys, network or models. They cover login checks on every route, uploads, saved job descriptions, analysis, history, and that users cannot reach each other's data. The PDF rendering test is skipped when Pango is not installed.

## 13. API Documentation

API routes are organized under:

| Route module | Purpose |
|---|---|
| `/auth` | Authentication |
| `/resume` | Resume operations |
| `/jd` | Job description operations |
| `/analysis` | Resume analysis |
| `/history` | Analysis history |

For exact endpoint URLs, HTTP methods, request schemas, and response examples, use the running FastAPI Swagger documentation at `/docs`.

## 14. Current Development Status

The project has an existing modular FastAPI backend, analysis services, Supabase integration code, Jinja2 report templates, and a working PDF generation workflow.

The following areas should be verified and finalized before declaring the backend production-ready.

### Backend finalization

- [ ] Review and standardize project structure.
- [ ] Verify all API routes.
- [ ] Review authentication and authorization.
- [ ] Verify Supabase integration and RLS policies.
- [ ] Verify resume upload and file validation.
- [ ] Complete end-to-end orchestration integration.
- [ ] Verify analysis persistence and history retrieval.
- [ ] Review error handling and API response consistency.
- [ ] Test all services and edge cases.
- [ ] Verify PDF reports with different analysis results.
- [x] Add comprehensive API tests.
- [ ] Review security and performance.

### Frontend development

- [x] Design application layout and navigation.
- [x] Build registration and login pages.
- [x] Build dashboard.
- [x] Implement resume upload interface.
- [x] Build job description input interface.
- [x] Display ATS scores and analysis results.
- [x] Display skill validation and keyword gaps.
- [x] Display feedback and recommendations.
- [x] Implement PDF download.
- [x] Build analysis history.
- [x] Integrate frontend with FastAPI APIs.

### Final deployment

- [ ] Configure production environment variables.
- [ ] Configure CORS for production.
- [ ] Deploy backend.
- [ ] Deploy frontend.
- [ ] Configure production database security.
- [ ] Perform end-to-end testing.

## 15. Contribution Guidelines

Developers interested in contributing should follow these guidelines:

1. Clone the repository.
2. Create and activate a virtual environment.
3. Install dependencies.
4. Configure environment variables.
5. Understand the modular backend architecture.
6. Create a separate feature branch.
7. Follow the existing service and router separation.
8. Write tests for new functionality.
9. Avoid committing credentials or personal resume data.
10. Submit changes through a pull request.

Example:

```bash
git checkout -b feature/your-feature-name
```

## 16. Development Principles

The project follows these architectural principles:

- Keep API routes lightweight.
- Put business logic inside service modules.
- Use orchestration for coordinating multiple services.
- Keep database operations separated from business logic.
- Use Pydantic schemas for request and response validation.
- Keep credentials in environment variables.
- Write reusable and testable functions.
- Maintain consistent error handling.
- Avoid unnecessary coupling between modules.

## 17. Future Enhancements

Potential future improvements include:

- Multiple resume version management.
- Resume improvement suggestions based on target job roles.
- More detailed ATS compatibility insights.
- Advanced semantic matching.
- Support for additional document formats.
- Resume comparison across multiple job descriptions.
- User dashboard with analysis trends.
- Cloud deployment and scalable processing.

## 18. Project Repository

**GitHub:** https://github.com/AsthaNemu/ATS-Scorer

---

**Project:** ATS Resume Analyzer  
**Backend:** Python + FastAPI  
**Database:** Supabase  
**AI Integration:** Groq API  
**Report Generation:** Jinja2 + WeasyPrint

*This documentation describes the current project structure and intended functionality. Verify individual endpoint behavior, database schemas, and deployment settings against the implementation before production use.*