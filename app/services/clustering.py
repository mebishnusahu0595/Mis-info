from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    _sbert_model = SentenceTransformer("all-MiniLM-L6-v2")
    def embed_texts(texts: List[str]) -> List[List[float]]:
        embs = _sbert_model.encode(texts, convert_to_numpy=True)
        return embs.tolist()
except Exception:
    # Fallback
    from sklearn.feature_extraction.text import TfidfVectorizer
    import numpy as np
    def embed_texts(texts: List[str]) -> List[List[float]]:
        vec = TfidfVectorizer(max_features=300)
        mat = vec.fit_transform(texts)
        return mat.toarray().tolist()

from sklearn.cluster import AgglomerativeClustering

def compute_centroid(vectors: List[List[float]]):
    import numpy as np
    arr = np.array(vectors, dtype=float)
    if arr.size == 0:
        return []
    centroid = arr.mean(axis=0).tolist()
    return centroid

def cluster_embeddings(embeddings: List[List[float]], threshold: float = 1.5) -> List[Dict]:
    if not embeddings:
        return []
    try:
        clustering = AgglomerativeClustering(n_clusters=None, distance_threshold=threshold)
        labels = clustering.fit_predict(embeddings)
        clusters = {}
        for idx, label in enumerate(labels):
            clusters.setdefault(int(label), []).append(idx)
        result = []
        for cid, members in clusters.items():
            vecs = [embeddings[i] for i in members]
            centroid = compute_centroid(vecs)
            result.append({"cluster_id": cid, "member_indices": members, "centroid": centroid})
        return result
    except Exception as exc:
        logger.exception("Clustering failed: %s", exc)
        return []

def cluster_texts(texts: List[str], threshold: float = 1.5):
    embs = embed_texts(texts)
    return cluster_embeddings(embs, threshold=threshold)
