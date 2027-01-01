import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import (
    ALLOWED_ORIGINS,
    APP_DESCRIPTION,
    APP_TITLE,
    API_VERSION,
    DEMO_MODE,
    SPACY_MODEL_PRIMARY,
    SPACY_MODEL_SECONDARY,
    SENTENCE_TRANSFORMER_MODEL
)

from backend.api.routes import router

logger = logging.getLogger("ats_resume_scorer")


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting ATS Resume Analyzer API...")

    import spacy

    try:
        app.state.nlp = spacy.load(SPACY_MODEL_PRIMARY)
        logger.info(f"Loaded {SPACY_MODEL_PRIMARY}")

    except OSError:
        logger.warning(
            f"{SPACY_MODEL_PRIMARY} not found. Falling back to {SPACY_MODEL_SECONDARY}"
        )

        app.state.nlp = spacy.load(SPACY_MODEL_SECONDARY)
        logger.info(f"Loaded {SPACY_MODEL_SECONDARY}")

    logger.info(
        f"Loading SentenceTransformer: {SENTENCE_TRANSFORMER_MODEL}"
    )

    from sentence_transformers import SentenceTransformer

    app.state.embedder = SentenceTransformer(
        SENTENCE_TRANSFORMER_MODEL
    )

    logger.info("All models loaded. API is ready.")

    yield

    logger.info("Shutting down ATS Resume Analyzer API...")


app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=API_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(router)


@app.get("/")
async def root():
    return {
        "message": "ATS Resume Analyzer API Running"
    }


@app.get("/api/status")
async def api_status():
    return {"status": "ok", "demo_mode": DEMO_MODE}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
