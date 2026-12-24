from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..models import Profile, User
from ..schemas import ChangePasswordRequest, LoginRequest, RegisterRequest
from ..security import create_access_token, hash_password, verify_password
from ..services.rate_limit import enforce_rate_limit
from ..services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


def user_payload(user: User) -> dict:
    return {
        "id": user.id, "email": user.email, "role": user.role, "is_active": user.is_active,
        "email_verified": user.email_verified, "created_at": user.created_at.isoformat() + "Z",
        "profile": {
            "full_name": user.profile.full_name if user.profile else "",
            "language": user.profile.language if user.profile else "en",
            "country": user.profile.country if user.profile else "",
            "notifications_enabled": user.profile.notifications_enabled if user.profile else True,
        },
    }


def auth_response(user: User) -> dict:
    return {"access_token": create_access_token(user.id, user.role), "token_type": "bearer", "user": user_payload(user)}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "auth.register", 6, 600)
    settings = get_settings()
    email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail={"code": "EMAIL_IN_USE", "message": "An account with this email already exists."})
    user = User(email=email, password_hash=hash_password(payload.password), role="user", email_verified=settings.env != "production")
    db.add(user)
    db.flush()
    profile = Profile(user_id=user.id, full_name=payload.full_name.strip(), language=payload.language, country=payload.country.strip())
    db.add(profile)
    db.flush()
    user.profile = profile
    record_audit(db, user.id, "auth.registered", "user", user.id, {}, request.client.host if request.client else "")
    db.commit()
    return auth_response(user)


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "auth.login", 12, 300)
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect."})
    if not user.is_active:
        raise HTTPException(status_code=403, detail={"code": "ACCOUNT_DISABLED", "message": "This account is disabled. Contact support."})
    record_audit(db, user.id, "auth.login", "user", user.id, {}, request.client.host if request.client else "")
    db.commit()
    return auth_response(user)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": user_payload(user)}


@router.post("/change-password")
def change_password(payload: ChangePasswordRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enforce_rate_limit(request, "auth.change_password", 8, 600, user.id)
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail={"code": "WRONG_PASSWORD", "message": "Current password is incorrect."})
    if not any(c.isalpha() for c in payload.new_password) or not any(c.isdigit() for c in payload.new_password):
        raise HTTPException(status_code=422, detail={"code": "WEAK_PASSWORD", "message": "Password must include at least one letter and one number."})
    user.password_hash = hash_password(payload.new_password)
    record_audit(db, user.id, "auth.password_changed", "user", user.id)
    db.commit()
    return {"message": "Password changed."}
