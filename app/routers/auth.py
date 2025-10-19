from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.schemas.schemas import Token, AdminCreate
from app.core.security import create_access_token, oauth2_scheme, get_current_admin
from app.db.session import get_db
import app.crud.crud as crud
from datetime import timedelta
from app.core.config import settings

router = APIRouter()

@router.post("/token", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    valid = crud.verify_admin_credentials(db, form_data.username, form_data.password)
    if not valid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": form_data.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/register", dependencies=[Depends(get_current_admin)])
def register_admin(admin_in: AdminCreate, db: Session = Depends(get_db)):
    existing = crud.get_admin_by_username(db, admin_in.username)
    if existing:
        raise HTTPException(status_code=400, detail="Admin already exists")
    admin = crud.create_admin(db, admin_in.username, admin_in.password)
    return {"username": admin.username, "id": admin.id}
