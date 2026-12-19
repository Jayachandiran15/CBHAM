from typing import List
import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

EMBEDDING_DIM = 384


class EmbeddingEngine:
    """
    Deterministic L2-normalized dense embedding generator (384-d) combining
    word unigrams/bigrams and character n-grams for robust vector retrieval.
    """

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim
        self._word_vec = HashingVectorizer(
            n_features=dim,
            analyzer="word",
            ngram_range=(1, 2),
            alternate_sign=False,
            norm=None,
        )
        self._char_vec = HashingVectorizer(
            n_features=dim,
            analyzer="char_wb",
            ngram_range=(3, 5),
            alternate_sign=False,
            norm=None,
        )

    def embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        w = self._word_vec.transform(texts).toarray().astype(np.float32)
        c = self._char_vec.transform(texts).toarray().astype(np.float32)
        combined = 0.65 * w + 0.35 * c
        norms = np.linalg.norm(combined, axis=1, keepdims=True)
        norms = np.where(norms == 0.0, 1.0, norms)
        normalized = combined / norms
        return normalized.tolist()

    def embed_one(self, text: str) -> List[float]:
        return self.embed([text])[0]
