import logging
from typing import Tuple, List, Dict, Optional
from app.core.config import settings
from app.services import factcheck_adapters, clustering, translation_audio, notifications
from app.services.claim_evidence import find_evidence_for_post, EvidenceIndex
CLAIM_EVIDENCE_AVAILABLE = True
import app.crud.crud as crud
from app.schemas.schemas import VerificationCreate, VerificationRead
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

try:
    from transformers import pipeline
    _classifier = pipeline("text-classification", model="roberta-base")
    _sentiment = pipeline("sentiment-analysis")
    TRANSFORMERS_AVAILABLE = True
except Exception:
    TRANSFORMERS_AVAILABLE = False

try:
    import openai
    if settings.OPENAI_API_KEY:
        openai.api_key = settings.OPENAI_API_KEY
    OPENAI_AVAILABLE = True
except Exception:
    OPENAI_AVAILABLE = False

def classify_text(text: str) -> Tuple[str, float]:
    if TRANSFORMERS_AVAILABLE:
        try:
            out = _classifier(text[:512])
            if isinstance(out, list) and out:
                label = out[0].get("label", "UNVERIFIED").lower()
                score = float(out[0].get("score", 0.0))
                return label, score
        except Exception:
            logger.exception("Transformer classification failed, falling back.")
    lowered = text.lower()
    if any(k in lowered for k in ["fake", "hoax", "not true", "debunked"]):
        return "misinformation", 0.85
    return "unverified", 0.6

def generate_explanation(label: str, confidence: float, sources: List[Dict], text: str) -> str:
    import os
    pref = os.getenv('EXPLAINER_PREFERRED', 'auto').lower()
    # Try OpenAI first when preferred or auto
    if pref in ('openai', 'auto') and OPENAI_AVAILABLE and settings.OPENAI_API_KEY:
        try:
            logger.info("Attempting explanation via OpenAI")
            prompt = f"Summarize why the following content was labeled '{label}' with confidence {confidence:.2f} and provide a short explanation in plain language. Content: {text[:600]}"
            resp = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": "You are a fact-checking assistant."},
                          {"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.3,
            )
            txt = resp.choices[0].message.content.strip()
            logger.info("OpenAI explanation succeeded")
            return txt
        except Exception:
            logger.exception("OpenAI call failed")

    # Groq option: try when preferred or auto
    try:
        groq_key = os.getenv('GROQ_API_KEY')
        if pref in ('groq', 'auto') and groq_key:
            try:
                logger.info("Attempting explanation via Groq")
                from groq import Groq
                client = Groq(api_key=groq_key)
                completion = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[{"role": "user", "content": f"Summarize why the following content was labeled '{label}' with confidence {confidence:.2f} and provide a short explanation in plain language. Content: {text[:1000]}"}],
                    temperature=0.3,
                    max_tokens=512,
                    stream=False,
                )
                if getattr(completion, 'choices', None):
                    txt = completion.choices[0].message.content.strip()
                    logger.info("Groq explanation succeeded")
                    return txt
            except Exception:
                logger.exception("Groq call failed")
    except Exception:
        logger.exception("Groq fallback check failed")
    # Fallback deterministic explanation
    top_sources = ", ".join([s.get("source", "") for s in sources[:3]]) if sources else "no reputable sources"
    explanation = f"This content was labeled '{label}' (confidence {confidence:.2f}). Sources checked: {top_sources}."
    return explanation

def verify_post(db: Session, post_id: int) -> VerificationRead:
    post = crud.get_post(db, post_id)
    if not post:
        raise ValueError("Post not found")
    label, confidence = classify_text(post.text)
    # Query fact-check services
    sources = []
    try:
        sources += factcheck_adapters.query_google_fact_check(post.text) or []
    except Exception:
        logger.exception("Google fact-check adapter error.")
    try:
        sources += factcheck_adapters.query_politifact(post.text) or []
    except Exception:
        logger.exception("PolitiFact adapter error.")
    try:
        sources += factcheck_adapters.query_snopes(post.text) or []
    except Exception:
        logger.exception("Snopes adapter error.")

    recent = crud.list_recent_posts(db, limit=50)
    texts = [p.text for p in recent] + [post.text]
    clusters = clustering.cluster_texts(texts)
    # Find cluster that contains last index (the post)
    cluster_topic = "misc"
    related_post_ids = [post.id]
    if clusters:
        for c in clusters:
            if c["member_indices"] and (len(texts)-1) in c["member_indices"]:
                # map indices to post ids for members except the last one
                member_indices = [i for i in c["member_indices"] if i < len(recent)]
                related_post_ids = [recent[i].id for i in member_indices] + [post.id]
                cluster_topic = post.text[:200]
                # Save or update rumor cluster
                try:
                    centroid = c.get("centroid", [])
                    # Create RumorCluster
                    from app.models.models import RumorCluster
                    rc = RumorCluster(topic=cluster_topic, related_post_ids=related_post_ids, embedding_vector=centroid)
                    db.add(rc)
                    db.commit()
                except Exception:
                    logger.exception("Failed to persist rumor cluster.")
                break

    tone = "neutral"
    if TRANSFORMERS_AVAILABLE:
        try:
            s = _sentiment(post.text[:512])
            if isinstance(s, list) and s:
                tone = s[0].get("label", "NEUTRAL").lower()
        except Exception:
            logger.exception("Sentiment analysis failed.")
    else:
        lowered = post.text.lower()
        if any(w in lowered for w in ["angry", "hate", "furious"]):
            tone = "negative"
        elif any(w in lowered for w in ["happy", "great", "joy"]):
            tone = "positive"

    explanation = generate_explanation(label, confidence, sources, post.text)
    try:
        if CLAIM_EVIDENCE_AVAILABLE:
            # Build an evidence index from recent posts and external sources' snippets
            ev_texts = [p.text for p in recent]
            # include fact-check sources snippets if any
            for s in sources:
                if s.get("snippet"):
                    ev_texts.append(s.get("snippet"))
            idx = EvidenceIndex(ev_texts)
            claim, evidence_items = find_evidence_for_post(post.text, evidence_index=idx, top_k=5)
            evidence_summ = "; ".join([f"(sim={ei['sim_score']:.2f}) {ei['evidence'][:120]}" for ei in evidence_items])
            explanation = explanation + "\nEvidence:\n" + (evidence_summ or "No evidence found")
            entail = sum(1 for ei in evidence_items if ei.get("nli", {}).get("label", "").upper().startswith("ENTAIL"))
            contra = sum(1 for ei in evidence_items if ei.get("nli", {}).get("label", "").upper().startswith("CONTRAD"))
            if contra > entail and contra >= 1:
                label = "misinformation"
                confidence = max(confidence, 0.8)
            elif entail > contra and entail >= 1:
                label = "verified"
                confidence = max(confidence, 0.8)
    except Exception:
        logger.exception("Claim/evidence augmentation failed")
    if settings.DEFAULT_LANG and settings.DEFAULT_LANG != "en":
        try:
            explanation = translation_audio.translate_text(explanation, dest=settings.DEFAULT_LANG)
        except Exception:
            logger.exception("Translation failed.")

    # Save verification
    v_in = VerificationCreate(post_id=post.id, label=label, confidence=confidence, sources=sources)
    verification = crud.create_verification(db, v_in)
    try:
        # Not mandatory; just attempt if configured
        if settings.DEFAULT_LANG:
            translation_audio.synthesize_voice(explanation, lang=settings.DEFAULT_LANG)
    except Exception:
        logger.exception("TTS synthesis failed.")

    return VerificationRead.from_orm(verification)

def verify_posts(db: Session, post_ids: List[int]) -> List[VerificationRead]:
    results = []
    for pid in post_ids:
        try:
            v = verify_post(db, pid)
            results.append(v)
        except Exception:
            logger.exception("Verification failed for post %s", pid)
    return results
