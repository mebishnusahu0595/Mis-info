from pydantic import BaseSettings, PostgresDsn, Field
from typing import Optional, List, Any, Union

class Settings(BaseSettings):
    PROJECT_NAME: str = "Misinformation Detector Backend"
    LOG_LEVEL: str = "INFO"
    SQLALCHEMY_DATABASE_URL: PostgresDsn
    JWT_SECRET_KEY: str = Field(..., env="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    OPENAI_API_KEY: Optional[str] = None
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_WHATSAPP_FROM: Optional[str] = None
    GOOGLE_FACT_CHECK_API_KEY: Optional[str] = None
    POLITIFACT_API_KEY: Optional[str] = None
    SNOPES_API_KEY: Optional[str] = None
    TWITTER_API_KEY: Optional[str] = None
    FACEBOOK_API_KEY: Optional[str] = None
    WHATSAPP_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    GROQ_API_URL: Optional[str] = None
    GROQ_PROJECT: Optional[str] = None
    GROQ_DATASET: Optional[str] = None
    SCHEDULER_COLLECT_CRON: str = "*/5 * * * *"
    SCHEDULER_VERIFY_CRON: str = "*/10 * * * *"
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "adminpass"
    DEFAULT_LANG: str = "en"
    RSS_FEED_URLS: Optional[str] = "https://rss.cnn.com/rss/edition.rss"
    class Config:
        env_file = ".env"

settings = Settings()
