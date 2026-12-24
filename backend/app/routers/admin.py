from __future__ import annotations

import hashlib
import re
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import require_admin
from ..models import (
    AIUsageLog, AssetVersion, AuditLog, BugReport, Component, Device, DeviceModel, Diagnostic, KnowledgeArticle,
    Manufacturer, ThreeDAsset, User, utcnow,
)
from ..schemas import BugReportAdminUpdate
from ..services.audit import record_audit
from .account import _model_summary

router = APIRouter(prefix="/admin", tags=["admin"])


class UserAdminUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(user|admin)$")
    is_active: bool | None = None


class ReviewRequest(BaseModel):
    note: str = Field(default="", max_length=1000)
    quality: str = Field(default="acceptable", pattern="^(good|acceptable|needs_review|incorrect)$")


class KnowledgeInput(BaseModel):
    slug: str = Field(min_length=3, max_length=160, pattern=r"^[a-z0-9-]+$")
    category: str = Field(default="general", max_length=60)
    title_en: str = Field(min_length=2, max_length=240)
    title_ar: str = Field(min_length=2, max_length=240)
    summary_en: str = Field(default="", max_length=2000)
    summary_ar: str = Field(default="", max_length=2000)
    body_en: str = Field(min_length=10, max_length=20000)
    body_ar: str = Field(min_length=10, max_length=20000)
    tags: list[str] = Field(default_factory=list, max_length=40)
    published: bool = True


class ModelInput(BaseModel):
    category_id: int
    manufacturer_name: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=3, max_length=180, pattern=r"^[a-z0-9-]+$")
    version: str = Field(default="", max_length=80)
    release_year: int | None = Field(default=None, ge=1970, le=2100)
    asset_id: int
    notes_en: str = Field(default="", max_length=2000)
    notes_ar: str = Field(default="", max_length=2000)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


@router.get("/overview")
def admin_overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    now = utcnow()
    week_ago = now - timedelta(days=7)
    ai_calls = db.scalar(select(func.count(AIUsageLog.id)).where(AIUsageLog.created_at >= now - timedelta(days=30))) or 0
    ai_errors = db.scalar(select(func.count(AIUsageLog.id)).where(AIUsageLog.created_at >= now - timedelta(days=30), AIUsageLog.status == "error")) or 0
    return {
        "users_total": db.scalar(select(func.count(User.id))) or 0,
        "users_active": db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0,
        "users_new_7d": db.scalar(select(func.count(User.id)).where(User.created_at >= week_ago)) or 0,
        "diagnostics_total": db.scalar(select(func.count(Diagnostic.id))) or 0,
        "diagnostics_7d": db.scalar(select(func.count(Diagnostic.id)).where(Diagnostic.created_at >= week_ago)) or 0,
        "models_total": db.scalar(select(func.count(DeviceModel.id)).where(DeviceModel.is_supported.is_(True))) or 0,
        "knowledge_total": db.scalar(select(func.count(KnowledgeArticle.id))) or 0,
        "assets_total": db.scalar(select(func.count(ThreeDAsset.id))) or 0,
        "ai_calls_30d": int(ai_calls),
        "ai_errors_30d": int(ai_errors),
        "bug_reports_open": db.scalar(select(func.count(BugReport.id)).where(BugReport.status.in_(["open", "in_review"]))) or 0,
        "ai_configured": get_settings().ai_configured,
        "recent_errors": [
            {"id": a.id, "action": a.action, "entity": a.entity, "entity_id": a.entity_id, "detail": a.detail, "created_at": a.created_at.isoformat() + "Z"}
            for a in db.scalars(select(AuditLog).where(AuditLog.action.like("error.%")).order_by(AuditLog.id.desc()).limit(10)).all()
        ],
        "server_time": now.isoformat() + "Z",
    }


@router.get("/users")
def admin_users(q: str = Query(default="", max_length=100), limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    term = q.strip().lower()
    if term:
        users = [u for u in users if term in u.email.lower() or term in ((u.profile.full_name if u.profile else "").lower())]
    page = users[offset: offset + limit]
    result = []
    for u in page:
        result.append({
            "id": u.id, "email": u.email, "role": u.role, "is_active": u.is_active, "email_verified": u.email_verified,
            "full_name": u.profile.full_name if u.profile else "", "language": u.profile.language if u.profile else "en",
            "created_at": u.created_at.isoformat() + "Z",
            "diagnostic_count": db.scalar(select(func.count(Diagnostic.id)).where(Diagnostic.user_id == u.id)) or 0,
        })
    return {"users": result, "total": len(users), "limit": limit, "offset": offset}


@router.patch("/users/{user_id}")
def admin_update_user(user_id: str, payload: UserAdminUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail={"code": "USER_NOT_FOUND", "message": "User not found."})
    if user.id == admin.id and (payload.role == "user" or payload.is_active is False):
        raise HTTPException(status_code=400, detail={"code": "SELF_LOCKOUT", "message": "You cannot remove your own administrator access or disable your own account."})
    changes = {}
    if payload.role is not None and payload.role != user.role:
        user.role = payload.role
        changes["role"] = payload.role
    if payload.is_active is not None and payload.is_active != user.is_active:
        user.is_active = payload.is_active
        changes["is_active"] = payload.is_active
    record_audit(db, admin.id, "admin.user_updated", "user", user.id, changes)
    db.commit()
    return {"message": "User updated.", "user_id": user.id, "changes": changes}


@router.get("/diagnostics")
def admin_diagnostics(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    diags = db.scalars(select(Diagnostic).order_by(Diagnostic.id.desc())).all()
    reviews: dict[int, dict] = {}
    for log in db.scalars(select(AuditLog).where(AuditLog.action == "admin.diagnostic_reviewed").order_by(AuditLog.id.asc())).all():
        try:
            reviews[int(log.entity_id)] = {"quality": (log.detail or {}).get("quality", ""), "note": (log.detail or {}).get("note", ""), "reviewed_at": log.created_at.isoformat() + "Z"}
        except Exception:
            pass
    page = diags[offset: offset + limit]
    rows = []
    for d in page:
        owner = db.get(User, d.user_id)
        rows.append({
            "id": d.id, "report_number": f"SF3D-{d.id:06d}", "user_email": owner.email if owner else "(deleted user)",
            "model_name": d.model_name, "problem_description": d.problem_description[:240], "status": d.status,
            "confidence": d.confidence, "safety_level": d.safety_level, "language": d.language,
            "review": reviews.get(d.id), "created_at": d.created_at.isoformat() + "Z",
        })
    return {"diagnostics": rows, "total": len(diags), "limit": limit, "offset": offset}


@router.post("/diagnostics/{diagnostic_id}/review")
def admin_review_diagnostic(diagnostic_id: int, payload: ReviewRequest, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    diag = db.get(Diagnostic, diagnostic_id)
    if not diag:
        raise HTTPException(status_code=404, detail={"code": "DIAGNOSTIC_NOT_FOUND", "message": "Diagnostic not found."})
    record_audit(db, admin.id, "admin.diagnostic_reviewed", "diagnostic", str(diag.id), {"quality": payload.quality, "note": payload.note.strip()})
    db.commit()
    return {"message": "Diagnostic review recorded."}


@router.get("/ai-usage")
def admin_ai_usage(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.scalars(select(AIUsageLog).order_by(AIUsageLog.id.desc()).limit(200)).all()
    by_endpoint: dict[str, dict[str, int]] = {}
    for log in logs:
        bucket = by_endpoint.setdefault(log.endpoint, {"calls": 0, "errors": 0, "input_tokens": 0, "output_tokens": 0})
        bucket["calls"] += 1
        bucket["errors"] += 1 if log.status == "error" else 0
        bucket["input_tokens"] += log.input_tokens
        bucket["output_tokens"] += log.output_tokens
    return {
        "summary": by_endpoint,
        "recent": [
            {"id": l.id, "endpoint": l.endpoint, "model": l.model, "status": l.status, "input_tokens": l.input_tokens,
             "output_tokens": l.output_tokens, "latency_ms": l.latency_ms, "error": l.error[:300] if l.error else "",
             "created_at": l.created_at.isoformat() + "Z"}
            for l in logs[:60]
        ],
        "provider_configured": get_settings().ai_configured,
        "provider_model": get_settings().gemini_model,
    }


@router.get("/audit")
def admin_audit(action: str = Query(default="", max_length=80), limit: int = Query(default=50, ge=1, le=200), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    query = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
    if action:
        query = select(AuditLog).where(AuditLog.action.like(f"{action}%")).order_by(AuditLog.id.desc()).limit(limit)
    logs = db.scalars(query).all()
    return {"logs": [
        {"id": l.id, "user_id": l.user_id, "action": l.action, "entity": l.entity, "entity_id": l.entity_id,
         "detail": l.detail, "ip_address": l.ip_address, "created_at": l.created_at.isoformat() + "Z"}
        for l in logs
    ]}


# ---------- Bug reports (user feedback) ----------
def _bug_report_admin(r: BugReport, db: Session) -> dict:
    owner = db.get(User, r.user_id)
    return {
        "id": r.id, "user_email": owner.email if owner else "(deleted user)", "kind": r.kind,
        "title": r.title, "description": r.description, "page": r.page, "status": r.status,
        "admin_note": r.admin_note or "", "created_at": r.created_at.isoformat() + "Z",
        "updated_at": r.updated_at.isoformat() + "Z",
        "resolved_at": r.resolved_at.isoformat() + "Z" if r.resolved_at else None,
    }


@router.get("/bug-reports")
def admin_bug_reports(
    status: str = Query(default="", max_length=20),
    limit: int = Query(default=100, ge=1, le=200), offset: int = Query(default=0, ge=0),
    admin: User = Depends(require_admin), db: Session = Depends(get_db),
):
    query = select(BugReport).order_by(BugReport.id.desc())
    if status in ("open", "in_review", "resolved", "closed"):
        query = select(BugReport).where(BugReport.status == status).order_by(BugReport.id.desc())
    reports = db.scalars(query).all()
    page = reports[offset: offset + limit]
    return {"reports": [_bug_report_admin(r, db) for r in page], "total": len(reports), "limit": limit, "offset": offset}


@router.patch("/bug-reports/{report_id}")
def admin_update_bug_report(report_id: int, payload: BugReportAdminUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    report = db.get(BugReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail={"code": "BUG_REPORT_NOT_FOUND", "message": "Bug report not found."})
    report.status = payload.status
    report.admin_note = payload.admin_note.strip()
    if payload.status in ("resolved", "closed"):
        report.resolved_at = report.resolved_at or utcnow()
    else:
        report.resolved_at = None
    report.updated_at = utcnow()
    record_audit(db, admin.id, "admin.bug_report_updated", "bug_report", str(report.id), {"status": report.status})
    db.commit()
    db.refresh(report)
    return _bug_report_admin(report, db)


# ---------- Knowledge management ----------
def _article_admin(a: KnowledgeArticle, full: bool = True) -> dict:
    data = {
        "id": a.id, "slug": a.slug, "category": a.category, "title_en": a.title_en, "title_ar": a.title_ar,
        "summary_en": a.summary_en, "summary_ar": a.summary_ar, "tags": a.tags or [], "published": a.published,
        "reference_count": len(a.references or []), "updated_at": a.updated_at.isoformat() + "Z",
    }
    if full:
        data.update({"body_en": a.body_en, "body_ar": a.body_ar})
    return data


@router.get("/knowledge")
def admin_knowledge(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    articles = db.scalars(select(KnowledgeArticle).order_by(KnowledgeArticle.id)).all()
    return {"articles": [_article_admin(a) for a in articles]}


@router.post("/knowledge", status_code=201)
def admin_create_knowledge(payload: KnowledgeInput, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.scalar(select(KnowledgeArticle).where(KnowledgeArticle.slug == payload.slug)):
        raise HTTPException(status_code=409, detail={"code": "SLUG_IN_USE", "message": "An article with this slug already exists."})
    article = KnowledgeArticle(**payload.model_dump())
    db.add(article)
    db.flush()
    record_audit(db, admin.id, "admin.knowledge_created", "knowledge_article", str(article.id), {"slug": article.slug})
    db.commit()
    return _article_admin(article)


@router.put("/knowledge/{slug}")
def admin_update_knowledge(slug: str, payload: KnowledgeInput, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    article = db.scalar(select(KnowledgeArticle).where(KnowledgeArticle.slug == slug))
    if not article:
        raise HTTPException(status_code=404, detail={"code": "ARTICLE_NOT_FOUND", "message": "Knowledge article not found."})
    if payload.slug != article.slug and db.scalar(select(KnowledgeArticle).where(KnowledgeArticle.slug == payload.slug)):
        raise HTTPException(status_code=409, detail={"code": "SLUG_IN_USE", "message": "An article with this slug already exists."})
    for key, value in payload.model_dump().items():
        setattr(article, key, value)
    article.updated_at = utcnow()
    record_audit(db, admin.id, "admin.knowledge_updated", "knowledge_article", str(article.id), {"slug": article.slug})
    db.commit()
    return _article_admin(article)


# ---------- Catalog and 3D asset management ----------
@router.get("/assets")
def admin_assets(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    assets = db.scalars(select(ThreeDAsset).order_by(ThreeDAsset.id)).all()
    return {"assets": [
        {
            "id": a.id, "asset_uid": a.asset_uid, "name": a.name, "category_id": a.category_id, "file_url": a.file_url,
            "preview_url": a.preview_url, "version": a.version, "license": a.license,
            "is_representative": a.is_representative, "asset_metadata": a.asset_metadata,
            "versions": [
                {"id": v.id, "version": v.version, "file_url": v.file_url, "checksum_sha256": v.checksum_sha256,
                 "polygon_count": v.polygon_count, "created_at": v.created_at.isoformat() + "Z"}
                for v in db.scalars(select(AssetVersion).where(AssetVersion.asset_id == a.id).order_by(AssetVersion.id.desc())).all()
            ],
        }
        for a in assets
    ]}


@router.post("/assets/{asset_id}/validate")
def admin_validate_asset(asset_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    asset = db.get(ThreeDAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail={"code": "ASSET_NOT_FOUND", "message": "3D asset not found."})
    checks: list[dict[str, Any]] = []
    settings = get_settings()
    path = settings.static_dir / "models" / Path(asset.file_url).name
    checks.append({"check": "file_exists", "ok": path.exists(), "detail": path.name})
    if path.exists():
        raw = path.read_bytes()
        latest = db.scalar(select(AssetVersion).where(AssetVersion.asset_id == asset.id).order_by(AssetVersion.id.desc()))
        checks.append({"check": "checksum", "ok": bool(latest and hashlib.sha256(raw).hexdigest() == latest.checksum_sha256), "detail": "SHA-256 matches recorded version" if latest else "No recorded version"})
        try:
            import trimesh
            scene = trimesh.load(path, force="scene")
            nodes = set(scene.geometry.keys())
            checks.append({"check": "model_load", "ok": len(nodes) > 0, "detail": f"{len(nodes)} meshes loaded"})
            polygons = int(sum(len(g.faces) for g in scene.geometry.values()))
            checks.append({"check": "polygon_budget", "ok": polygons <= 150000, "detail": f"{polygons} triangles (budget 150,000)"})
            models = db.scalars(select(DeviceModel).where(DeviceModel.asset_id == asset.id)).all()
            for m in models:
                comps = db.scalars(select(Component).where(Component.device_model_id == m.id)).all()
                wanted = {c.node_name for c in comps}
                missing = sorted(wanted - nodes)
                checks.append({"check": f"components:{m.slug}", "ok": not missing, "detail": "All component node names found" if not missing else "Missing nodes: " + ", ".join(missing)})
            checks.append({"check": "materials", "ok": all(getattr(g.visual, "material", None) is not None for g in scene.geometry.values() if hasattr(g, "visual")), "detail": "PBR materials present"})
            checks.append({"check": "textures", "ok": True, "detail": "No external texture files required (material colors only)"})
        except Exception as exc:
            checks.append({"check": "model_load", "ok": False, "detail": f"Load failed: {type(exc).__name__}"})
    ok = all(c["ok"] for c in checks)
    record_audit(db, admin.id, "admin.asset_validated", "three_d_asset", str(asset.id), {"ok": ok})
    db.commit()
    return {"asset_id": asset.id, "ok": ok, "checks": checks}


@router.post("/assets/{asset_id}/versions", status_code=201)
async def admin_upload_asset_version(asset_id: int, file: UploadFile = File(...), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    asset = db.get(ThreeDAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail={"code": "ASSET_NOT_FOUND", "message": "3D asset not found."})
    raw = await file.read(40 * 1024 * 1024 + 1)
    if len(raw) > 40 * 1024 * 1024:
        raise HTTPException(status_code=413, detail={"code": "ASSET_TOO_LARGE", "message": "GLB files must be 40 MB or smaller."})
    if raw[:4] != b"glTF":
        raise HTTPException(status_code=422, detail={"code": "INVALID_GLB", "message": "Upload a binary glTF (.glb) file."})
    try:
        import io
        import trimesh
        scene = trimesh.load(io.BytesIO(raw), file_type="glb", force="scene")
        nodes = set(scene.geometry.keys())
    except Exception:
        raise HTTPException(status_code=422, detail={"code": "INVALID_GLB", "message": "The GLB file could not be loaded."})
    models = db.scalars(select(DeviceModel).where(DeviceModel.asset_id == asset.id)).all()
    for m in models:
        wanted = {c.node_name for c in db.scalars(select(Component).where(Component.device_model_id == m.id)).all()}
        missing = sorted(wanted - nodes)
        if missing:
            raise HTTPException(status_code=422, detail={"code": "COMPONENT_NODES_MISSING", "message": f"Model {m.slug} is missing nodes: {', '.join(missing)}"})
    version_parts = asset.version.split(".")
    try:
        new_version = ".".join(version_parts[:-1] + [str(int(version_parts[-1]) + 1)])
    except Exception:
        new_version = "1.0.1"
    filename = f"{asset.asset_uid}-{new_version}-{uuid.uuid4().hex[:6]}.glb"
    uploads = get_settings().static_dir / "models" / "versions"
    uploads.mkdir(parents=True, exist_ok=True)
    (uploads / filename).write_bytes(raw)
    asset.version = new_version
    asset.file_url = f"/static/models/versions/{filename}"
    asset.asset_metadata = {**(asset.asset_metadata or {}), "nodes": sorted(nodes), "polygons": int(sum(len(g.faces) for g in scene.geometry.values()))}
    v = AssetVersion(
        asset_id=asset.id, version=new_version, file_url=asset.file_url, checksum_sha256=hashlib.sha256(raw).hexdigest(),
        polygon_count=int(sum(len(g.faces) for g in scene.geometry.values())), notes=f"Uploaded by {admin.email} with node validation.",
    )
    db.add(v)
    record_audit(db, admin.id, "admin.asset_version_uploaded", "three_d_asset", str(asset.id), {"version": new_version, "file": filename})
    db.commit()
    return {"message": "New 3D asset version saved.", "version": new_version, "file_url": asset.file_url}


@router.post("/models", status_code=201)
def admin_create_model(payload: ModelInput, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    category = db.get(Device, payload.category_id)
    if not category:
        raise HTTPException(status_code=404, detail={"code": "CATEGORY_NOT_FOUND", "message": "Device category not found."})
    asset = db.get(ThreeDAsset, payload.asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail={"code": "ASSET_NOT_FOUND", "message": "3D asset not found."})
    if db.scalar(select(DeviceModel).where(DeviceModel.slug == payload.slug)):
        raise HTTPException(status_code=409, detail={"code": "SLUG_IN_USE", "message": "A device model with this slug already exists."})
    mfr_name = payload.manufacturer_name.strip()
    mfr = db.scalar(select(Manufacturer).where(func.lower(Manufacturer.name) == mfr_name.lower()))
    if not mfr:
        slug = _slugify(mfr_name) or f"manufacturer-{uuid.uuid4().hex[:6]}"
        mfr = Manufacturer(name=mfr_name, slug=slug)
        db.add(mfr)
        db.flush()
    model = DeviceModel(
        category_id=category.id, manufacturer_id=mfr.id, asset_id=asset.id, name=payload.name.strip(), slug=payload.slug,
        version=payload.version.strip(), release_year=payload.release_year, is_supported=True,
        notes_en=payload.notes_en or "Supported model. 3D visualization uses the assigned representative educational asset.",
        notes_ar=payload.notes_ar or "طراز مدعوم. يستخدم العرض ثلاثي الأبعاد النموذج التعليمي التمثيلي المخصص.",
    )
    db.add(model)
    db.flush()
    template_model = db.scalar(select(DeviceModel).where(DeviceModel.category_id == category.id, DeviceModel.id != model.id).order_by(DeviceModel.id))
    if template_model:
        for c in db.scalars(select(Component).where(Component.device_model_id == template_model.id).order_by(Component.sort_order)).all():
            db.add(Component(
                category_id=category.id, device_model_id=model.id, slug=c.slug, node_name=c.node_name,
                name_en=c.name_en, name_ar=c.name_ar, description_en=c.description_en, description_ar=c.description_ar,
                specs=c.specs, safety_tags=c.safety_tags, related_slugs=c.related_slugs, sort_order=c.sort_order,
            ))
    record_audit(db, admin.id, "admin.model_created", "device_model", str(model.id), {"slug": model.slug, "asset_id": asset.id})
    db.commit()
    return {"message": "Device model added to the supported catalog.", "model": _model_summary(db, model.id)}
