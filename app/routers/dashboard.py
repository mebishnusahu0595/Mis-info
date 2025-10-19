from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_admin
import app.crud.crud as crud
from app.schemas.schemas import DashboardStats
from app.limits import limiter

router = APIRouter(dependencies=[Depends(get_current_admin)])

@router.get("/", response_model=DashboardStats)
@limiter.limit("5/minute")
def dashboard(db: Session = Depends(get_db), request: Request = None):
    counts = crud.get_counts(db)
    recent = crud.list_recent_rumors(db, limit=10)
    return DashboardStats(
        posts_count=counts.get("posts_count", 0),
        clusters_count=counts.get("clusters_count", 0),
        verifications_count=counts.get("verifications_count", 0),
        recent_rumors=recent
    )
