from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.schemas import PostCreate
from app.services.collectors import collect_posts
from app.limits import limiter

router = APIRouter()

@router.post("/")
@limiter.limit("10/minute")
def collect(payload: dict, db: Session = Depends(get_db), request: Request = None):
    platform = payload.get("platform")
    params = payload.get("params", {})
    if not platform:
        raise HTTPException(status_code=400, detail="platform is required")
    inserted_ids = collect_posts(platform, params or {}, db)
    return {"inserted_ids": inserted_ids}
