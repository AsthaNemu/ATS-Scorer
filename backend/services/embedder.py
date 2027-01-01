import hashlib
from collections import OrderedDict

import numpy as np
import onnxruntime
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from backend.core.config import EMBEDDING_MODEL, EMBEDDING_MODEL_REVISION

# The model's own limit; longer texts are cut off.
MAX_TOKENS = 256
BATCH_SIZE = 16
# Scoring compares each skill with the same sentences, so recent vectors are kept.
CACHE_SIZE = 1000


class Embedder:
    """
    Turns text into unit-length vectors whose dot product is their similarity.

    Runs the all-MiniLM-L6-v2 sentence model with ONNX Runtime, which needs far
    less memory than PyTorch. Files are downloaded once, then cached.
    """

    def __init__(self):
        def fetch(filename):
            return hf_hub_download(
                EMBEDDING_MODEL, filename, revision=EMBEDDING_MODEL_REVISION
            )

        self._tokenizer = Tokenizer.from_file(fetch("tokenizer.json"))
        self._tokenizer.enable_truncation(MAX_TOKENS)
        self._tokenizer.enable_padding()

        options = onnxruntime.SessionOptions()
        # More threads only compete with each other on a small server.
        options.intra_op_num_threads = 1
        # Give memory back after each run instead of keeping the peak.
        options.enable_cpu_mem_arena = False
        self._session = onnxruntime.InferenceSession(
            fetch("onnx/model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self._cache: OrderedDict[bytes, np.ndarray] = OrderedDict()

    def encode(self, texts: str | list[str]) -> np.ndarray:
        """One vector for a string, or one row per item for a list."""
        if isinstance(texts, str):
            return self.encode([texts])[0]
        if not texts:
            return np.empty((0, 384), dtype=np.float32)

        # Keyed by hash so resume text itself isn't held in memory.
        keys = [hashlib.sha256(text.encode("utf-8", "replace")).digest() for text in texts]
        found = {key: self._cache[key] for key in keys if key in self._cache}
        missing = {
            key: text for key, text in zip(keys, texts) if key not in found
        }
        # Similar lengths together, so short texts aren't padded to a long one.
        pending = sorted(missing.items(), key=lambda item: len(item[1]))
        for i in range(0, len(pending), BATCH_SIZE):
            batch = pending[i:i + BATCH_SIZE]
            vectors = self._encode_batch([text for _, text in batch])
            found.update(zip((key for key, _ in batch), vectors))

        for key, vector in found.items():
            self._cache[key] = vector
            self._cache.move_to_end(key)
        while len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)

        return np.stack([found[key] for key in keys])

    def _encode_batch(self, texts: list[str]) -> np.ndarray:
        encoded = self._tokenizer.encode_batch(texts)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        tokens = self._session.run(None, {
            "input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
            "attention_mask": mask,
            "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64),
        })[0]
        # Average the real tokens, ignoring padding.
        weights = mask[..., None].astype(np.float32)
        vectors = (tokens * weights).sum(axis=1) / weights.sum(axis=1)
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
