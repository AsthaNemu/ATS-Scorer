
import logging
import spacy

from backend.services.embedder import Embedder

from backend.core.config import (
    SPACY_MODEL_PRIMARY,
    SPACY_MODEL_SECONDARY,
    SPACY_UNUSED,
)

logger = logging.getLogger("ats_resume_scorer")


# ==========================================
# LOAD SPACY NLP MODEL
# ==========================================

def load_spacy_model():

    try:
        logger.info(f"Loading spaCy model: {SPACY_MODEL_PRIMARY}")
        nlp = spacy.load(SPACY_MODEL_PRIMARY, exclude=SPACY_UNUSED)
        logger.info("Primary spaCy model loaded successfully.")
        return nlp

    except OSError:

        logger.warning(
            f"Primary model {SPACY_MODEL_PRIMARY} not found. "
            "Trying secondary model."
        )

        try:
            nlp = spacy.load(SPACY_MODEL_SECONDARY, exclude=SPACY_UNUSED)
            logger.info("Secondary spaCy model loaded successfully.")
            return nlp

        except OSError as exc:
            raise RuntimeError(
                "Neither primary nor secondary spaCy model is installed."
            ) from exc
# ==========================================
# LOAD EMBEDDING MODEL
# ==========================================

def load_embedder():

    try:
        logger.info(
            "Loading embedding model."
        )

        embedder = Embedder()

        logger.info(
            "Embedding model loaded successfully."
        )

        return embedder

    except Exception as exc:

        logger.exception(
            "Failed to load embedding model."
        )

        raise RuntimeError(
            "Unable to load embedding model."
        ) from exc


# ==========================================
# LOAD ALL MODELS
# ==========================================

def load_all_models():

    nlp = load_spacy_model()

    embedder = load_embedder()

    return {
        "nlp": nlp,
        "embedder": embedder,
    }
