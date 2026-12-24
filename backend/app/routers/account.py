from __future__ import annotations

import json
import shutil
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..models import (
    DeviceModel, Diagnostic, Notification, Profile, SavedDevice,
    User, UserFavorite, utcnow,
)
from ..schemas import DeleteAccountRequest, ProfileUpdate, SettingsUpdate
from ..security import verify_password
from ..services.audit import record_audit
from .auth import user_payload

router = APIRouter(prefix="/account", tags=["account"])


class SavedDeviceCreate(BaseModel):
    device_model_id: int
    nickname: str = Field(default="", max_length=120)
    serial_note: str = Field(default="", max_length=200)


def _model_summary(db: Session, model_id: int) -> dict | None:
    m = db.get(DeviceModel, model_id)
    if not m or not m.is_supported:
        return None
    return {
        "id": m.id, "name": m.name, "slug": m.slug, "version": m.version,
        "manufacturer": m.manufacturer.name if m.manufacturer else "",
        "category_slug": m.category.slug if m.category else "",
        "category_name_en": m.category.name_en if m.category else "",
        "category_name_ar": m.category.name_ar if m.category else "",
        "preview_url": m.asset.preview_url if m.asset else "",
    }


def _profile_dict(user: User) -> dict:
    p = user.profile
    return {
        "full_name": p.full_name if p else "", "language": p.language if p else "en",
        "country": p.country if p else "", "notifications_enabled": p.notifications_enabled if p else True,
    }


def _diag_summary(d: Diagnostic) -> dict:
    return {
        "id": d.id, "report_number": f"SF3D-{d.id:06d}", "model_name": d.model_name,
        "manufacturer": d.model.manufacturer.name if d.model and d.model.manufacturer else "",
        "category_slug": d.model.category.slug if d.model and d.model.category else "",
        "problem_description": d.problem_description, "status": d.status, "confidence": d.confidence,
        "safety_level": d.safety_level, "language": d.language,
        "screenshot_count": len((d.report.screenshots if d.report else []) or []),
        "created_at": d.created_at.isoformat() + "Z",
    }


def _notification_out(n: Notification) -> dict:
    return {
        "id": n.id, "kind": n.kind, "title_en": n.title_en, "title_ar": n.title_ar,
        "body_en": n.body_en, "body_ar": n.body_ar, "read": n.read_at is not None,
        "created_at": n.created_at.isoformat() + "Z",
    }


@router.get("/overview")
def overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diags = db.scalars(select(Diagnostic).where(Diagnostic.user_id == user.id).order_by(Diagnostic.created_at.desc(), Diagnostic.id.desc())).all()
    notes = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc(), Notification.id.desc()).limit(30)).all()
    fav_ids = db.scalars(select(UserFavorite.device_model_id).where(UserFavorite.user_id == user.id)).all()
    saved = db.scalars(select(SavedDevice).where(SavedDevice.user_id == user.id).order_by(SavedDevice.created_at.desc())).all()

    seen_models: set[int] = set()
    recent_models = []
    for d in diags:
        if d.device_model_id not in seen_models:
            seen_models.add(d.device_model_id)
            info = _model_summary(db, d.device_model_id)
            if info:
                recent_models.append(info)
        if len(recent_models) >= 4:
            break

    return {
        "user": user_payload(user),
        "notifications": [_notification_out(n) for n in notes[:12]],
        "unread_notifications": sum(1 for n in notes if n.read_at is None),
        "recent_diagnostics": [_diag_summary(d) for d in diags[:5]],
        "diagnostic_count": len(diags),
        "recent_models": recent_models,
        "favorites": [x for x in (_model_summary(db, i) for i in fav_ids) if x],
        "saved_devices": [
            {"id": s.id, "nickname": s.nickname, "serial_note": s.serial_note, "model": _model_summary(db, s.device_model_id)}
            for s in saved
        ],
    }


@router.patch("/profile")
def update_profile(payload: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = user.profile or Profile(user_id=user.id)
    if user.profile is None:
        db.add(profile)
    if payload.full_name is not None:
        profile.full_name = payload.full_name.strip()[:120]
    if payload.country is not None:
        profile.country = payload.country.strip()[:80]
    record_audit(db, user.id, "account.profile_updated", "user", user.id)
    db.commit()
    return {"profile": _profile_dict(user), "message": "Profile updated."}


@router.patch("/settings")
def update_settings(payload: SettingsUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = user.profile or Profile(user_id=user.id)
    if user.profile is None:
        db.add(profile)
    if payload.language is not None:
        profile.language = payload.language
    if payload.notifications_enabled is not None:
        profile.notifications_enabled = payload.notifications_enabled
    record_audit(db, user.id, "account.settings_updated", "user", user.id, payload.model_dump(exclude_none=True))
    db.commit()
    return {"profile": _profile_dict(user), "message": "Settings updated."}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notes = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc(), Notification.id.desc()).limit(50)).all()
    return {"notifications": [_notification_out(n) for n in notes], "unread": sum(1 for n in notes if n.read_at is None)}


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.get(Notification, notification_id)
    if not note or note.user_id != user.id:
        raise HTTPException(status_code=404, detail={"code": "NOTIFICATION_NOT_FOUND", "message": "Notification not found."})
    note.read_at = utcnow()
    db.commit()
    return {"message": "Notification marked as read."}


@router.post("/notifications/read-all")
def read_all_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notes = db.scalars(select(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))).all()
    for n in notes:
        n.read_at = utcnow()
    db.commit()
    return {"message": "All notifications marked as read.", "count": len(notes)}


@router.post("/favorites/{model_id}", status_code=201)
def add_favorite(model_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not _model_summary(db, model_id):
        raise HTTPException(status_code=404, detail={"code": "MODEL_NOT_FOUND", "message": "Supported device model not found."})
    existing = db.scalar(select(UserFavorite).where(UserFavorite.user_id == user.id, UserFavorite.device_model_id == model_id))
    if not existing:
        db.add(UserFavorite(user_id=user.id, device_model_id=model_id))
        record_audit(db, user.id, "account.favorite_added", "device_model", str(model_id))
        db.commit()
    return {"message": "Added to favorites.", "favorite": True}


@router.delete("/favorites/{model_id}")
def remove_favorite(model_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fav = db.scalar(select(UserFavorite).where(UserFavorite.user_id == user.id, UserFavorite.device_model_id == model_id))
    if fav:
        db.delete(fav)
        record_audit(db, user.id, "account.favorite_removed", "device_model", str(model_id))
        db.commit()
    return {"message": "Removed from favorites.", "favorite": False}


@router.post("/saved-devices", status_code=201)
def add_saved_device(payload: SavedDeviceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not _model_summary(db, payload.device_model_id):
        raise HTTPException(status_code=404, detail={"code": "MODEL_NOT_FOUND", "message": "Supported device model not found."})
    existing = db.scalar(select(SavedDevice).where(SavedDevice.user_id == user.id, SavedDevice.device_model_id == payload.device_model_id))
    if existing:
        existing.nickname = payload.nickname.strip()
        existing.serial_note = payload.serial_note.strip()
        saved = existing
    else:
        saved = SavedDevice(user_id=user.id, device_model_id=payload.device_model_id, nickname=payload.nickname.strip(), serial_note=payload.serial_note.strip())
        db.add(saved)
        db.flush()
    record_audit(db, user.id, "account.device_saved", "saved_device", str(saved.id))
    db.commit()
    return {"id": saved.id, "message": "Device saved to your account."}


@router.delete("/saved-devices/{saved_id}")
def delete_saved_device(saved_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    saved = db.get(SavedDevice, saved_id)
    if not saved or saved.user_id != user.id:
        raise HTTPException(status_code=404, detail={"code": "SAVED_DEVICE_NOT_FOUND", "message": "Saved device not found."})
    db.delete(saved)
    record_audit(db, user.id, "account.saved_device_removed", "saved_device", str(saved_id))
    db.commit()
    return {"message": "Saved device removed."}


@router.get("/export")
def export_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diags = db.scalars(select(Diagnostic).where(Diagnostic.user_id == user.id).order_by(Diagnostic.id)).all()
    fav_ids = db.scalars(select(UserFavorite.device_model_id).where(UserFavorite.user_id == user.id)).all()
    saved = db.scalars(select(SavedDevice).where(SavedDevice.user_id == user.id)).all()
    notes = db.scalars(select(Notification).where(Notification.user_id == user.id)).all()
    data: dict[str, Any] = {
        "exported_at": utcnow().isoformat() + "Z",
        "account": {"id": user.id, "email": user.email, "role": user.role, "created_at": user.created_at.isoformat() + "Z", "email_verified": user.email_verified},
        "profile": _profile_dict(user),
        "diagnostics": [
            {
                "id": d.id, "report_number": f"SF3D-{d.id:06d}", "device_model_id": d.device_model_id, "model_name": d.model_name,
                "problem_description": d.problem_description, "symptoms": d.symptoms or [], "answers": d.answers or {},
                "language": d.language, "status": d.status, "confidence": d.confidence, "safety_level": d.safety_level,
                "professional_help_required": d.professional_help_required, "result": d.result or {},
                "images": [{"original_name": i.original_name, "mime_type": i.mime_type, "size_bytes": i.size_bytes} for i in d.images or []],
                "screenshots": list((d.report.screenshots if d.report else []) or []),
                "created_at": d.created_at.isoformat() + "Z",
            }
            for d in diags
        ],
        "favorites": [{"device_model_id": i, "model": _model_summary(db, i)} for i in fav_ids],
        "saved_devices": [{"id": s.id, "device_model_id": s.device_model_id, "nickname": s.nickname, "serial_note": s.serial_note, "created_at": s.created_at.isoformat() + "Z"} for s in saved],
        "notifications": [_notification_out(n) for n in notes],
        "note": "Uploaded image binary files are private and are not embedded in this JSON export. Contact support if you need a copy of the image files.",
    }
    record_audit(db, user.id, "account.data_exported", "user", user.id)
    db.commit()
    stamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    body = json.dumps(data, ensure_ascii=False, indent=2)
    return Response(content=body, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="smart-fix-3d-export-{stamp}.json"'})


@router.delete("")
def delete_account(payload: DeleteAccountRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.confirmation.strip() != "DELETE":
        raise HTTPException(status_code=422, detail={"code": "CONFIRMATION_REQUIRED", "message": "Type DELETE to confirm account deletion."})
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=400, detail={"code": "WRONG_PASSWORD", "message": "Password is incorrect."})
    diag_ids = [d.id for d in db.scalars(select(Diagnostic).where(Diagnostic.user_id == user.id)).all()]
    user_id = user.id
    record_audit(db, user_id, "account.deleted", "user", user_id)
    db.delete(user)
    db.commit()
    settings = get_settings()
    for diag_id in diag_ids:
        shutil.rmtree(settings.storage_dir / "diagnostics" / str(diag_id), ignore_errors=True)
        shutil.rmtree(settings.storage_dir / "reports" / str(diag_id), ignore_errors=True)
    return {"message": "Account and personal data deleted. Diagnostic history and saved reports were removed."}
