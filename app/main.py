from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from loguru import logger
from fastapi import Request
from starlette.responses import JSONResponse
from dotenv import load_dotenv
import os

# Load local .env file (if present) so settings pick up GROQ_API_KEY and other secrets
load_dotenv()

from app.core.config import settings
from app.logging_config import configure_logging
from app.db.session import engine, SessionLocal
from app.scheduler.scheduler import start_scheduler
from app.limits import limiter  
from slowapi.util import get_remote_address
from app.routers import auth as auth_router
from app.routers import collect as collect_router
from app.routers import verify as verify_router
from app.routers import alert as alert_router
from app.routers import status as status_router
from app.routers import dashboard as dashboard_router
from starlette.staticfiles import StaticFiles
from starlette.responses import FileResponse
from pathlib import Path

import app.crud.crud as crud

app = FastAPI(title="Misinformation Detector Backend", docs_url="/docs")

# Serve frontend static files from the /frontend folder at the root path so
# the UI and API are same-origin. This helps the frontend call API endpoints
# without additional CORS or proxying.
frontend_path = Path(__file__).resolve().parents[1] / 'frontend'
if frontend_path.exists():
    # Prefer a dedicated `frontend/static` directory for assets (this maps
    # /static/* -> frontend/static/*). If that doesn't exist, fall back to
    # serving files directly from `frontend` so legacy layouts keep working.
    static_dir = frontend_path / 'static'
    if static_dir.exists():
        app.mount('/static', StaticFiles(directory=str(static_dir), html=True), name='static')
    else:
        app.mount('/static', StaticFiles(directory=str(frontend_path), html=True), name='static')

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
configure_logging(settings)

# Attach limiter to app state so routers/middleware can use it if needed
app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)

@app.on_event("startup")
async def on_startup():
    logger.info("Starting Misinformation Detector Backend")
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        logger.info("Database connection successful")
    except Exception as exc:
        logger.exception("Database connection failed")
    # Start scheduler
    try:
        start_scheduler(app)
        logger.info("Scheduler started")
    except Exception as exc:
        logger.exception("Failed to start scheduler")
    # Seed initial admin
    try:
        db = SessionLocal()
        crud.create_initial_admin(db)
        db.close()
        logger.info("Initial admin ensured")
    except Exception as exc:
        logger.exception("Failed to ensure initial admin")

@app.on_event("shutdown")
async def on_shutdown():
    logger.info("Shutting down Misinformation Detector Backend")

# Mount routers
app.include_router(auth_router.router, prefix="/auth", tags=["auth"])
app.include_router(collect_router.router, prefix="/collect", tags=["collect"])
app.include_router(verify_router.router, prefix="/verify", tags=["verify"])
app.include_router(alert_router.router, prefix="/alert", tags=["alert"])
app.include_router(status_router.router, prefix="/status", tags=["status"])
app.include_router(dashboard_router.router, prefix="/dashboard", tags=["dashboard"])

# Root - serve frontend index.html if present, otherwise a JSON message
@app.get("/", include_in_schema=False)
async def root():
    index_file = frontend_path / 'index.html'
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "Misinformation Detector Backend. Visit /docs for API documentation."}
