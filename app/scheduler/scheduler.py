import logging
from apscheduler.schedulers.background import BackgroundScheduler
from typing import Any
from app.core.config import settings
from app.db.session import SessionLocal
from app.services.collectors import collect_posts
import app.crud.crud as crud
from app.services.verifier import verify_posts

logger = logging.getLogger(__name__)

def _collect_job():
    logger.info("Scheduled collect job running")
    db = SessionLocal()
    try:
        rss_urls = []
        if settings.RSS_FEED_URLS:
            rss_urls = [u.strip() for u in settings.RSS_FEED_URLS.split(",") if u.strip()]
        ids = collect_posts("rss", {"urls": rss_urls}, db)
        logger.info("Collected %d posts", len(ids))
    except Exception:
        logger.exception("Scheduled collect job failed")
    finally:
        db.close()

def _verify_job():
    logger.info("Scheduled verify job running")
    db = SessionLocal()
    try:
        recent = crud.list_recent_posts(db, limit=50)
        ids = [p.id for p in recent]
        if ids:
            verify_posts(db, ids)
            logger.info("Verified %d posts", len(ids))
    except Exception:
        logger.exception("Scheduled verify job failed")
    finally:
        db.close()

_scheduler: BackgroundScheduler = None

def start_scheduler(app):
    global _scheduler
    if _scheduler and _scheduler.running:
        return
    _scheduler = BackgroundScheduler()
    try:
        # Parse cron strings in settings like "*/5 * * * *"
        # APScheduler cron doesn't accept that directly, schedule as interval fallback
        _scheduler.add_job(_collect_job, "interval", minutes=5, id="collect_job")
        _scheduler.add_job(_verify_job, "interval", minutes=10, id="verify_job")
        _scheduler.start()
        logger.info("APScheduler started with collect and verify jobs")
    except Exception:
        logger.exception("Failed to start APScheduler")
