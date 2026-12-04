"""Candidate retrieval on CPU, scoped to one DMA and the existing time window."""
from functools import lru_cache
import logging
import os
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

BUNDLE = Path(__file__).resolve().parents[1] / "data" / "onnx_v4"

@lru_cache(maxsize=1)
def encoder(path):
    from .embedder import BanglishOnnxEmbedder
    return BanglishOnnxEmbedder(path)

@lru_cache(maxsize=2048)
def embedding(path, text):
    return encoder(path).encode([text])[0]

def score_window(rows, normalized, force_lexical=False):
    default_matcher = "tfidf" if os.getenv("RENDER", "").lower() == "true" else "onnx"
    enabled = (os.getenv("NEURAHACK_MATCHER") or default_matcher).lower() != "tfidf" and not force_lexical
    if enabled:
        try:
            path = os.getenv("NEURAHACK_ONNX_DIR") or str(BUNDLE)
            model = encoder(path)
            vectors = np.stack([embedding(path, r["text"]) for r in rows])
            if not np.isfinite(vectors).all():
                raise ValueError("Nonfinite embedding")
            def scores(start, end):
                return enumerate(np.clip(vectors[start:end] @ vectors[end], -1, 1))
            return scores, model.recommended_dup_threshold, "ONNX v4", False
        except Exception as error:
            logging.getLogger("neurahack").warning('{"event":"matcher_fallback","error_type":"%s"}', type(error).__name__)
    matrix = TfidfVectorizer(analyzer="char", ngram_range=(3,5)).fit_transform(
        [" " + t + " " if len(t.strip()) >= 2 else " … " for t in normalized])
    def scores(start, end):
        similar = (matrix[end] @ matrix[start:end].T).tocoo()
        return zip(similar.col, similar.data)
    return scores, .70, "TF-IDF", enabled or force_lexical
