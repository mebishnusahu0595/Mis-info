from loguru import logger
import sys
from app.core.config import settings

def configure_logging(settings):
    logger.remove()
    logger.add(
        sys.stdout,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        level=settings.LOG_LEVEL,
    )
