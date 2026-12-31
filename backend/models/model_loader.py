
import logging
import spacy

from sentence_transformers import SentenceTransformer

from backend.core.config import (
    SPACY_MODEL_PRIMARY,
    SPACY_MODEL_SECONDARY,
    SENTENCE_TRANSFORMER_MODEL,
)

logger = logging.getLogger("ats_resume_scorer")


# ==========================================
# LOAD SPACY NLP MODEL
# ==========================================

def load_spacy_model():

    try:
        logger.info(f"Loading spaCy model: {SPACY_MODEL_PRIMARY}")
        nlp = spacy.load(SPACY_MODEL_PRIMARY)
        logger.info("Primary spaCy model loaded successfully.")
        return nlp

    except OSError:

        logger.warning(
            f"Primary model {SPACY_MODEL_PRIMARY} not found. "
            "Trying secondary model."
        )

        try:
            nlp = spacy.load(SPACY_MODEL_SECONDARY)
            logger.info("Secondary spaCy model loaded successfully.")
            return nlp

        except OSError as exc:
            raise RuntimeError(
                "Neither primary nor secondary spaCy model is installed."
            ) from exc
# ==========================================
# LOAD SENTENCE TRANSFORMER MODEL
# ==========================================

def load_sentence_transformer():

    try:
        logger.info(
            f"Loading SentenceTransformer: "
            f"{SENTENCE_TRANSFORMER_MODEL}"
        )

        embedder = SentenceTransformer(
            SENTENCE_TRANSFORMER_MODEL
        )

        logger.info(
            "SentenceTransformer loaded successfully."
        )

        return embedder

    except Exception as exc:

        logger.exception(
            "Failed to load SentenceTransformer model."
        )

        raise RuntimeError(
            "Unable to load SentenceTransformer model."
        ) from exc


# ==========================================
# LOAD ALL MODELS
# ==========================================

def load_all_models():

    nlp = load_spacy_model()

    embedder = load_sentence_transformer()

    return {
        "nlp": nlp,
        "embedder": embedder,
    }
