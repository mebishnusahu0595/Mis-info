from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float, ForeignKey, func, Index
from sqlalchemy.orm import relationship
from app.db.session import Base

class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(50), nullable=False)
    text = Column(Text, nullable=False)
    author = Column(String(200), nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    url = Column(String(1000), nullable=True)

class RumorCluster(Base):
    __tablename__ = "rumor_clusters"
    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(300), nullable=False)
    related_post_ids = Column(JSON, nullable=False)  # list of ints
    embedding_vector = Column(JSON, nullable=False)  # list of floats

class Verification(Base):
    __tablename__ = "verifications"
    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    label = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False)
    sources = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    post = relationship("Post", backref="verifications")

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    verification_id = Column(Integer, ForeignKey("verifications.id"), nullable=False)
    recipients = Column(JSON, nullable=False)
    sent_time = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(50), nullable=False, default="pending")

    __table_args__ = (
        Index("ix_alert_verification_id", "verification_id"),
    )

class Admin(Base):
    __tablename__ = "admins"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
