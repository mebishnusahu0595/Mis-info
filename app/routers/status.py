from fastapi import APIRouter
from sqlalchemy import text
from app.db.session import engine
from app.core.config import settings

router = APIRouter()

@router.get("/")
def status():
    db_status = "unreachable"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "unreachable"
    return {"status": "ok", "db": db_status, "version": settings.PROJECT_NAME}

@router.get("/ready")
def ready():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"ready": True}
    except Exception:
        return {"ready": False}
