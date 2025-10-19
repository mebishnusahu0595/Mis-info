from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.schemas import AlertCreate, AlertRead
from app.services.notifications import send_whatsapp_message
import app.crud.crud as crud
from app.limits import limiter

router = APIRouter()

@router.post("/", response_model=AlertRead)
@limiter.limit("10/minute")
def send_alert(alert_in: AlertCreate, db: Session = Depends(get_db), request: Request = None):
    verification = crud.get_verification(db, alert_in.verification_id)
    if not verification:
        raise HTTPException(status_code=404, detail="Verification not found")
    # Compose message
    label = verification.label
    confidence = verification.confidence
    sources = verification.sources or []
    message = f"Verification result: {label} (confidence {confidence:.2f})."
    if sources:
        top = sources[:3]
        urls = ", ".join([s.get("url", "") or s.get("title", "") for s in top])
        message += f" Sources: {urls}"
    # Send
    result = send_whatsapp_message(alert_in.recipients, message)
    status_str = "sent" if result.get("sent_count", 0) > 0 else "failed"
    saved = crud.create_alert(db, alert_in, status=status_str)
    return AlertRead.from_orm(saved)
