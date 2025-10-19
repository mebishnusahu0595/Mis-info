from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.verifier import verify_post, verify_posts
from app.schemas.schemas import VerificationRead
from app.services.verifier import classify_text, generate_explanation
from app.services import factcheck_adapters
from app.db.session import get_db
from sqlalchemy.orm import Session
import app.crud.crud as crud
from app.schemas.schemas import VerificationCreate, VerificationRead, PostCreate
try:
    from app.services.claim_evidence import find_evidence_for_post, EvidenceIndex
    CLAIM_EVIDENCE_AVAILABLE = True
except Exception:
    CLAIM_EVIDENCE_AVAILABLE = False
from typing import List
from pydantic import BaseModel
from app.limits import limiter

router = APIRouter()

class VerifyMany(BaseModel):
    post_ids: List[int]

class VerifySingle(BaseModel):
    post_id: int


class RawVerify(BaseModel):
    text: str = None
    url: str = None

@router.post("/", response_model=List[VerificationRead])
@limiter.limit("10/minute")
def verify_many(payload: VerifyMany, db: Session = Depends(get_db), request: Request = None):
    results = verify_posts(db, payload.post_ids)
    return results

@router.post("/single", response_model=VerificationRead)
@limiter.limit("10/minute")
def verify_single(payload: VerifySingle, db: Session = Depends(get_db), request: Request = None):
    try:
        v = verify_post(db, payload.post_id)
        return v
    except ValueError:
        raise HTTPException(status_code=404, detail="Post not found")
    except Exception:
        raise HTTPException(status_code=500, detail="Verification failed")


@router.post("/raw")
@limiter.limit("10/minute")
def verify_raw(payload: RawVerify, request: Request = None, db: Session = Depends(get_db)):
    if not (payload.text or payload.url):
        raise HTTPException(status_code=400, detail="Provide 'text' or 'url' in payload")
    text = payload.text
    if not text and payload.url:
        try:
            import requests
            r = requests.get(payload.url, timeout=8)
            r.raise_for_status()
            html = r.text
            try:
                from readability import Document
                doc = Document(html)
                summary = doc.summary()
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(summary, 'html.parser')
                text = soup.get_text(separator=' ', strip=True)
            except Exception:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(html, "html.parser")
                article = soup.find('article')
                if article:
                    text = article.get_text(separator=' ', strip=True)
                else:
                    text = soup.get_text(separator=' ', strip=True)
        except Exception:
            raise HTTPException(status_code=502, detail="Failed to fetch or parse URL")

    try:
        label, confidence = classify_text(text)
    except Exception:
        raise HTTPException(status_code=500, detail="Classification failed")

    # Map label to True/False
    if label.lower() == "misinformation":
        label = "False"
    else:
        label = "True"

    sources = []
    try:
        sources += factcheck_adapters.query_google_fact_check(text) or []
    except Exception:
        pass
    try:
        sources += factcheck_adapters.query_politifact(text) or []
    except Exception:
        pass
    try:
        sources += factcheck_adapters.query_snopes(text) or []
    except Exception:
        pass
    try:
        sources += factcheck_adapters.query_groq(text) or []
    except Exception:
        pass
    try:
        sources += factcheck_adapters.query_web_fact_check(text) or []
    except Exception:
        pass

    # Check for GROQ verdict and update label/explanation
    groq_source = next((s for s in sources if s.get('source') == 'groq' and s.get('verdict')), None)
    if groq_source:
        label = groq_source['verdict'].capitalize()  # "True" or "False"
        confidence = 0.9  # High confidence for GROQ verdict
        reasons_pro = groq_source.get('reasons_pro', [])
        reasons_con = groq_source.get('reasons_con', [])
        explanation = f"Verdict: {label}. Reasons supporting True: {'; '.join(reasons_pro)}. Reasons supporting False: {'; '.join(reasons_con)}."
    else:
        explanation = generate_explanation(label, confidence, sources, text)

    save_flag = bool(getattr(payload, 'save', False))
    if save_flag:
        try:
            p_in = PostCreate(platform='web', text=text, author=None, url=payload.url)
            post = crud.create_post(db, p_in)
            v_in = VerificationCreate(post_id=post.id, label=label, confidence=confidence, sources=sources)
            verification = crud.create_verification(db, v_in)
            return VerificationRead.from_orm(verification)
        except Exception:
            raise HTTPException(status_code=500, detail="Failed to persist verification")

    return {
        "label": label,
        "confidence": confidence,
        "explanation": explanation,
        "sources": sources,
        "evidence": [],
        "text": text[:8000],
    }
