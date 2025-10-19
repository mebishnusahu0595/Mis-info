from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class PostCreate(BaseModel):
    platform: str
    text: str
    author: Optional[str] = None
    timestamp: Optional[datetime] = None
    url: Optional[str] = None

class PostRead(BaseModel):
    id: int
    platform: str
    text: str
    author: Optional[str]
    timestamp: datetime
    url: Optional[str]

    class Config:
        orm_mode = True

class VerificationCreate(BaseModel):
    post_id: int
    label: Optional[str] = None
    confidence: Optional[float] = None
    sources: Optional[list] = None

class VerificationRead(BaseModel):
    id: int
    post_id: int
    label: str
    confidence: float
    sources: list
    created_at: datetime

    class Config:
        orm_mode = True

class AlertCreate(BaseModel):
    verification_id: int
    recipients: List[str]

class AlertRead(BaseModel):
    id: int
    verification_id: int
    recipients: List[str]
    sent_time: Optional[datetime]
    status: str

    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class AdminCreate(BaseModel):
    username: str
    password: str

class DashboardStats(BaseModel):
    posts_count: int
    clusters_count: int
    verifications_count: int
    recent_rumors: List[dict]
