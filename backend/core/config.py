
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# --------------------------------------------------
# 1. API Metadata
# --------------------------------------------------

APP_TITLE = "ATS RESUME ANALYZER API"
API_VERSION = "1.0.0"
APP_DESCRIPTION = "Analyse resumes against job descriptions using NLP and ML."


# --------------------------------------------------
# 2. CORS Configuration
# --------------------------------------------------

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
]


# --------------------------------------------------
# 3. File Upload Configuration
# --------------------------------------------------

MAX_FILE_SIZE_MB = 5
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

SUPPORTED_MIME_TYPES = {
    "application/pdf": "pdf",
    "application/msword": "doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
}


# --------------------------------------------------
# 4. NLP Configuration
# --------------------------------------------------

SPACY_MODEL_PRIMARY = "en_core_web_md"
SPACY_MODEL_SECONDARY = "en_core_web_sm"

# Only named entities (places) are used. Skipping the rest saves memory.
SPACY_UNUSED = ["tok2vec", "tagger", "parser", "attribute_ruler", "lemmatizer"]

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


# --------------------------------------------------
# 5. ATS Scoring Configuration
# --------------------------------------------------

# These weights match the current calculate_overall_score()
# implementation in ats_scoring.py.

SCORE_WEIGHTS = {
    "formatting": 20,
    "keywords": 25,
    "content": 25,
    "ats_compatibility": 30,
}

# Skill validation is currently calculated separately
# and is not included in the overall ATS score.

SKILL_VALIDATION_MAX_SCORE = 15


# --------------------------------------------------
# 6. Job Description Matching Configuration
# --------------------------------------------------

JD_KEYWORD_WEIGHT = 0.6
JD_SEMANTIC_WEIGHT = 0.4


# --------------------------------------------------
# 7. Groq Configuration
# --------------------------------------------------

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)


# --------------------------------------------------
# 8. Supabase Configuration
# --------------------------------------------------

SUPABASE_URL = os.getenv("SUPABASE_URL", "")

# SUPABASE_KEY is the name older versions of the README used.
SUPABASE_PUBLISHABLE_KEY = (
    os.getenv("SUPABASE_PUBLISHABLE_KEY")
    or os.getenv("SUPABASE_KEY", "")
)


# --------------------------------------------------
# 9. Demo Mode
# --------------------------------------------------

# Set by backend/dev/run_demo.py, which replaces Supabase and Groq with
# local stand-ins. Only used to label the UI.

DEMO_MODE = os.getenv("DEMO_MODE") == "1"


