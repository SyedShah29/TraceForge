from __future__ import annotations
from typing import Optional


class SemanticChecker:
    """
    Replaces brittle exact-string-equality with cosine similarity scoring.
    Uses all-MiniLM-L6-v2 — runs locally on CPU, ~80 MB, ~5 ms per pair.
    No API key required.
    """

    MODEL_NAME = "all-MiniLM-L6-v2"
    DEFAULT_THRESHOLD = 0.85

    def __init__(self, threshold: float = DEFAULT_THRESHOLD) -> None:
        self.threshold = threshold
        self._model = None

    def _get_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.MODEL_NAME)
            except ImportError:
                raise RuntimeError("Run: pip install sentence-transformers")
        return self._model

    def score(self, expected: str, actual: str) -> float:
        """Return cosine similarity between two observation strings (0.0–1.0)."""
        if not expected and not actual:
            return 1.0
        if not expected or not actual:
            return 0.0

        # Exact match short-circuit (fast path)
        if expected.strip() == actual.strip():
            return 1.0

        model = self._get_model()
        import numpy as np
        embs = model.encode([expected.strip(), actual.strip()], normalize_embeddings=True)
        return float(np.dot(embs[0], embs[1]))

    def match(self, expected: str, actual: str) -> tuple[bool, float]:
        """Returns (is_match, score). is_match=True if score >= threshold."""
        sim = self.score(expected, actual)
        return sim >= self.threshold, sim

    def structural_match(self, expected: str, actual: str) -> tuple[bool, float]:
        """
        For JSON/CSV observations: check structural equality via deepdiff.
        Falls back to semantic score if parsing fails.
        """
        import json
        try:
            exp_obj = json.loads(expected)
            act_obj = json.loads(actual)
            from deepdiff import DeepDiff
            diff = DeepDiff(exp_obj, act_obj, ignore_order=True)
            if not diff:
                return True, 1.0
            # Small diff still partial credit
            score = max(0.0, 1.0 - len(diff) * 0.1)
            return score >= self.threshold, score
        except (json.JSONDecodeError, Exception):
            return self.match(expected, actual)

    def best_match(self, expected: str, actual: str) -> tuple[bool, float, str]:
        """
        Automatically chooses structural (for JSON) or semantic matching.
        Returns (is_match, score, method_used).
        """
        stripped = expected.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            is_match, score = self.structural_match(expected, actual)
            return is_match, score, "structural"
        is_match, score = self.match(expected, actual)
        return is_match, score, "semantic"
