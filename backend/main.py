import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.core.config import (
    ALLOWED_ORIGINS,
    APP_DESCRIPTION,
    APP_TITLE,
    API_VERSION,
    DEMO_MODE,
    SPACY_MODEL_PRIMARY,
    SPACY_MODEL_SECONDARY,
    SPACY_UNUSED,
    EMBEDDING_MODEL
)

from backend.api.routes import router

logger = logging.getLogger("ats_resume_scorer")


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting ATS Resume Analyzer API...")

    import spacy

    try:
        app.state.nlp = spacy.load(SPACY_MODEL_PRIMARY, exclude=SPACY_UNUSED)
        logger.info(f"Loaded {SPACY_MODEL_PRIMARY}")

    except OSError:
        logger.warning(
            f"{SPACY_MODEL_PRIMARY} not found. Falling back to {SPACY_MODEL_SECONDARY}"
        )

        app.state.nlp = spacy.load(SPACY_MODEL_SECONDARY, exclude=SPACY_UNUSED)
        logger.info(f"Loaded {SPACY_MODEL_SECONDARY}")

    logger.info(
        f"Loading embedding model: {EMBEDDING_MODEL}"
    )

    from backend.services.embedder import Embedder

    app.state.embedder = Embedder()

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


@app.get("/api/status")
async def api_status():
    return {"status": "ok", "demo_mode": DEMO_MODE}


# --------------------------------------------------
# FRONTEND
# --------------------------------------------------

# In production this app also serves the built React site. During development
# the Vite server does that, and this folder may not exist.
FRONTEND_DIR = (Path(__file__).parent.parent / "frontend" / "dist").resolve()


@app.get("/{path:path}", include_in_schema=False)
async def frontend(path: str):

    if path == "api" or path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")

    index = FRONTEND_DIR / "index.html"

    if not index.is_file():
        if path:
            raise HTTPException(status_code=404, detail="Not Found")
        return {"message": "ATS Resume Analyzer API Running"}

    file = (FRONTEND_DIR / path).resolve()

    if file.is_relative_to(FRONTEND_DIR) and file.is_file():
        return FileResponse(file)

    if path.startswith("assets/"):
        raise HTTPException(status_code=404, detail="Not Found")

    # Page addresses such as /history are handled by React. Always check for a
    # new version so visitors aren't stuck on an old one after a deploy.
    return FileResponse(index, headers={"Cache-Control": "no-cache"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
