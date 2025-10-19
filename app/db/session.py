from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session as SQLAlchemySession
from app.core.config import settings
from contextlib import contextmanager

engine = create_engine(settings.SQLALCHEMY_DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=SQLAlchemySession)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
