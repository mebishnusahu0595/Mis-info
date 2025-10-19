import requests
import feedparser
import logging
import time
from datetime import datetime
from typing import List, Dict
from app.schemas.schemas import PostCreate
from app.core.config import settings
import app.crud.crud as crud
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

def collect_from_rss(urls: List[str]) -> List[PostCreate]:
    results: List[PostCreate] = []
    for url in urls:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:20]:
                text = getattr(entry, "summary", "") or getattr(entry, "title", "")
                author = getattr(entry, "author", None)
                published = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published = datetime.fromtimestamp(time.mktime(entry.published_parsed))
                link = getattr(entry, "link", None)
                p = PostCreate(platform="rss", text=text, author=author, timestamp=published, url=link)
                results.append(p)
        except Exception as exc:
            logger.exception("Failed to parse RSS %s: %s", url, exc)
    return results

def collect_from_twitter(query: str = None, api_key: str = None) -> List[PostCreate]:
    if not api_key:
        logger.warning("Twitter API key not provided. Skipping Twitter collection.")
        return []
    logger.info("Twitter collection is a placeholder in this deployment.")
    return []

def collect_from_facebook(params: Dict = None, api_key: str = None) -> List[PostCreate]:
    logger.info("Facebook collection placeholder.")
    return []

def collect_from_whatsapp_business(params: Dict = None) -> List[PostCreate]:
    logger.info("WhatsApp Business collection placeholder.")
    return []

def collect_posts(platform: str, params: Dict, db: Session) -> List[int]:
    platform = platform.lower()
    collected: List[PostCreate] = []
    if platform == "rss":
        urls = []
        env_urls = settings.RSS_FEED_URLS or ""
        if params and isinstance(params.get("urls"), list):
            urls = params.get("urls")
        elif env_urls:
            urls = [u.strip() for u in env_urls.split(",") if u.strip()]
        collected = collect_from_rss(urls)
    elif platform == "twitter":
        api_key = settings.TWITTER_API_KEY
        collected = collect_from_twitter(params.get("query") if params else None, api_key)
    elif platform == "facebook":
        collected = collect_from_facebook(params, settings.FACEBOOK_API_KEY)
    elif platform == "whatsapp":
        collected = collect_from_whatsapp_business(params)
    else:
        logger.warning("Unknown platform requested: %s", platform)
        return []

    ids = []
    for p in collected:
        try:
            created = crud.create_post(db, p)
            ids.append(created.id)
        except Exception:
            logger.exception("Failed to persist post: %s", p.text[:50])
    return ids
