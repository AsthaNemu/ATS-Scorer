import zlib

import numpy as np


class FakeEmbedder:
    """Hashed bag-of-words vectors: shared words give similar vectors."""

    def encode(self, texts, **kwargs):
        if isinstance(texts, str):
            return self._vector(texts)
        return np.array([self._vector(text) for text in texts])

    @staticmethod
    def _vector(text):
        vector = np.zeros(256)
        for word in text.lower().split():
            vector[zlib.crc32(word.encode()) % 256] += 1
        return vector / (np.linalg.norm(vector) or 1)
