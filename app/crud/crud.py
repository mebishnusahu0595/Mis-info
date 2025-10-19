from sqlalchemy.orm import Session
from sqlalchemy import func, select
from app import models
from app.schemas import schemas
from app.core.security import get_password_hash, verify_password
from app.core.config import settings
from datetime import datetime

def create_post(db: Session, post_in: schemas.PostCreate):
    post = models.Post(
        platform=post_in.platform,
        text=post_in.text,
        author=post_in.author,
        timestamp=post_in.timestamp,
        url=post_in.url,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post

def get_post(db: Session, post_id: int):
    return db.query(models.Post).filter(models.Post.id == post_id).first()

def list_recent_posts(db: Session, limit: int = 50):
    return db.query(models.Post).order_by(models.Post.timestamp.desc()).limit(limit).all()

def create_verification(db: Session, v_in: schemas.VerificationCreate):
    verification = models.Verification(
        post_id=v_in.post_id,
        label=v_in.label or "unverified",
        confidence=v_in.confidence or 0.0,
        sources=v_in.sources or [],
    )
    db.add(verification)
    db.commit()
    db.refresh(verification)
    return verification

def get_verification(db: Session, id: int):
    return db.query(models.Verification).filter(models.Verification.id == id).first()

def create_alert(db: Session, alert_in: schemas.AlertCreate, status: str = "pending"):
    sent_time = None
    if status == "sent":
        sent_time = datetime.utcnow()
    alert = models.Alert(
        verification_id=alert_in.verification_id,
        recipients=alert_in.recipients,
        sent_time=sent_time,
        status=status,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert

def get_counts(db: Session):
    posts_count = db.query(func.count(models.Post.id)).scalar() or 0
    clusters_count = db.query(func.count(models.RumorCluster.id)).scalar() or 0
    verifications_count = db.query(func.count(models.Verification.id)).scalar() or 0
    return {
        "posts_count": posts_count,
        "clusters_count": clusters_count,
        "verifications_count": verifications_count,
    }

def list_recent_rumors(db: Session, limit: int = 10):
    clusters = db.query(models.RumorCluster).order_by(models.RumorCluster.id.desc()).limit(limit).all()
    results = []
    for c in clusters:
        results.append({
            "cluster_id": c.id,
            "topic": c.topic,
            "related_post_ids": c.related_post_ids,
        })
    return results

def get_admin_by_username(db: Session, username: str):
    return db.query(models.Admin).filter(models.Admin.username == username).first()

def create_admin(db: Session, username: str, password: str):
    hashed = get_password_hash(password)
    admin = models.Admin(username=username, hashed_password=hashed)
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin

def verify_admin_credentials(db: Session, username: str, password: str) -> bool:
    admin = get_admin_by_username(db, username)
    if not admin:
        return False
    return verify_password(password, admin.hashed_password)

def create_initial_admin(db: Session):
    admin = get_admin_by_username(db, settings.ADMIN_USERNAME)
    if admin:
        return admin
    return create_admin(db, settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD)
