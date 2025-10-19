
from typing import List, Dict, Tuple
import logging
import os
from app.core.config import settings

logger = logging.getLogger(__name__)

USE_HEAVY = os.getenv("MISINFO_HEAVY_MODELS", "0") not in ("0", "", "false", "False", "no")

# Try to import ML libs; availability flags will be used for graceful fallbacks
try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    from scipy.spatial.distance import cdist
    SBERT_AVAILABLE = True
except Exception:
    SBERT_AVAILABLE = False

try:
    from transformers import pipeline as hf_pipeline
    TRANSFORMERS_AVAILABLE = True
except Exception:
    TRANSFORMERS_AVAILABLE = False


def extract_claim(text: str) -> str:
    """Very small claim-extraction heuristic. Replace with a proper model later."""
    s = text.strip()
    if not s:
        return ""
    idx = s.find('.')
    if idx == -1 or idx > 200:
        return s[:200]
    return s[:idx+1]


class EvidenceIndex:
    """In-memory index of evidence texts and embeddings. For production use a vector DB.

    This implementation lazily loads a small SentenceTransformer by default so it avoids
    large downloads unless MISINFO_HEAVY_MODELS=1 is set.
    """
    def __init__(self, texts: List[str] = None, model_name: str = None):
        self.texts = texts or []
        self.embs = None
        self._model = None
        # default small model
        self.model_name = model_name or os.getenv("MISINFO_SBERT_MODEL", "all-MiniLM-L6-v2")
        if SBERT_AVAILABLE and self.texts:
            try:
                self._model = SentenceTransformer(self.model_name)
                self.embs = self._model.encode(self.texts, convert_to_numpy=True)
            except Exception:
                logger.exception("Failed to init SBERT model; falling back to text-only index")
                self.embs = None

    def _ensure_model(self):
        if not SBERT_AVAILABLE:
            return False
        if self._model is None:
            try:
                self._model = SentenceTransformer(self.model_name)
            except Exception:
                logger.exception("Failed to load SBERT model")
                return False
        return True

    def add_texts(self, texts: List[str]):
        if not texts:
            return
        if self._ensure_model():
            try:
                new_embs = self._model.encode(texts, convert_to_numpy=True)
                if self.embs is None or len(self.embs) == 0:
                    self.embs = new_embs
                else:
                    self.embs = np.vstack([self.embs, new_embs])
            except Exception:
                logger.exception("Failed to encode new texts")
        self.texts.extend(texts)

    def query(self, query_text: str, top_k: int = 5) -> List[Tuple[str, float]]:
        """Return top_k evidence tuples (text, score) sorted by similarity (higher is better)."""
        if not self.texts:
            return []
        if self._ensure_model() and self.embs is not None:
            try:
                q_emb = self._model.encode([query_text], convert_to_numpy=True)
                sims = 1 - cdist(q_emb, self.embs, metric="cosine")[0]
                idxs = sims.argsort()[::-1][:top_k]
                return [(self.texts[i], float(sims[i])) for i in idxs]
            except Exception:
                logger.exception("Embedding query failed, falling back to text-match")
        # fallback: simple substring match scoring
        res = []
        q = query_text.lower()
        for t in self.texts:
            score = 1.0 if q in t.lower() else 0.0
            res.append((t, score))
        res = sorted(res, key=lambda x: x[1], reverse=True)[:top_k]
        return res


def run_nli(premise: str, hypothesis: str) -> Dict:
    """Return NLI result dict with label and score.

    Behavior:
    - If MISINFO_HEAVY_MODELS=1 and transformers are available, try to use a proper NLI model
      (controlled by MISINFO_NLI_MODEL). This may download large weights.
    - Otherwise, fall back to a fast embedding-similarity heuristic (if SBERT available) or
      a simple keyword heuristic.
    """
    # Option: heavy HF model (opt-in)
    if USE_HEAVY and TRANSFORMERS_AVAILABLE:
        try:
            model_name = os.getenv("MISINFO_NLI_MODEL", "roberta-large-mnli")
            classifier = hf_pipeline("text-classification", model=model_name)
            out = classifier(f"{premise} \n\n {hypothesis}")
            if isinstance(out, list) and out:
                return out[0]
        except Exception:
            logger.exception("Heavy NLI pipeline failed; falling back")

    # Lightweight embedding-based heuristic if SBERT is available
    if SBERT_AVAILABLE:
        try:
            model_name = os.getenv("MISINFO_SBERT_MODEL", "all-MiniLM-L6-v2")
            model = SentenceTransformer(model_name)
            p_emb = model.encode([premise], convert_to_numpy=True)
            h_emb = model.encode([hypothesis], convert_to_numpy=True)
            sim = 1 - cdist(p_emb, h_emb, metric="cosine")[0][0]
            # map similarity to coarse NLI labels
            if sim >= 0.70:
                return {"label": "ENTAILMENT", "score": float(sim)}
            return {"label": "NEUTRAL", "score": float(sim)}
        except Exception:
            logger.exception("Embedding-based NLI fallback failed")

    # Final fallback heuristic: keyword overlap
    p = premise.lower()
    h = hypothesis.lower()
    if any(word in p for word in h.split()[:5]):
        return {"label": "ENTAILMENT", "score": 0.65}
    return {"label": "NEUTRAL", "score": 0.5}


def find_evidence_for_post(text: str, evidence_index: EvidenceIndex = None, top_k: int = 5):
    claim = extract_claim(text)
    idx = evidence_index or EvidenceIndex([])
    top = idx.query(claim, top_k=top_k)
    evidence_items = []
    for ev_text, score in top:
        nli = run_nli(ev_text, claim)
        evidence_items.append({"evidence": ev_text, "sim_score": score, "nli": nli})
    return claim, evidence_items
