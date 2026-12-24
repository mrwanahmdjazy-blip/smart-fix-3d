from __future__ import annotations

import base64
import hashlib
import io
import json
import secrets
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..models import (
    Component, DeviceModel, Diagnostic, DiagnosticImage, DiagnosticObservation, DiagnosticReport, User, utcnow,
)
from ..schemas import ShareScreenshot
from ..services.ai import AIConfigurationError, AIProviderError, clarify_questions, diagnose
from ..services.rate_limit import enforce_rate_limit
from ..services.reports import generate_report_pdf
from ..services.audit import record_audit

router = APIRouter(prefix="/diagnostics", tags=["diagnostics"])
shared_router = APIRouter(prefix="/shared", tags=["shared"])


def _get_owned(db: Session, user: User, diagnostic_id: int) -> Diagnostic:
    diag = db.get(Diagnostic, diagnostic_id)
    if not diag or diag.user_id != user.id:
        raise HTTPException(status_code=404, detail={"code": "DIAGNOSTIC_NOT_FOUND", "message": "Diagnostic not found."})
    return diag


def serialize_diagnostic(diag: Diagnostic, base: str = "/api/v1", share_base: str | None = None) -> dict:
    report = diag.report
    shots = (report.screenshots if report else []) or []
    screenshots = [f"{share_base or base}/diagnostics/{diag.id}/screenshots/{i}" for i in range(len(shots))]
    return {
        "id": diag.id, "report_number": f"SF3D-{diag.id:06d}", "device_model_id": diag.device_model_id,
        "model_name": diag.model_name,
        "manufacturer": diag.model.manufacturer.name if diag.model and diag.model.manufacturer else "",
        "category_slug": diag.model.category.slug if diag.model and diag.model.category else "",
        "version": diag.model.version if diag.model else "",
        "problem_description": diag.problem_description, "symptoms": diag.symptoms or [], "answers": diag.answers or {},
        "language": diag.language, "status": diag.status, "confidence": diag.confidence,
        "summary": diag.summary, "safety_level": diag.safety_level,
        "professional_help_required": diag.professional_help_required, "result": diag.result or {},
        "images": [
            {"id": img.id, "url": f"{base}/diagnostics/images/{img.id}", "original_name": img.original_name, "mime_type": img.mime_type}
            for img in (diag.images or [])
        ],
        "screenshots": screenshots,
        "has_report": report is not None,
        "share_token": diag.share_token,
        "provider": diag.provider, "model_used": diag.model_used,
        "created_at": diag.created_at.isoformat() + "Z", "updated_at": diag.updated_at.isoformat() + "Z",
    }


def _summarize(diag: Diagnostic) -> dict:
    return {
        "id": diag.id, "report_number": f"SF3D-{diag.id:06d}", "model_name": diag.model_name,
        "manufacturer": diag.model.manufacturer.name if diag.model and diag.model.manufacturer else "",
        "category_slug": diag.model.category.slug if diag.model and diag.model.category else "",
        "problem_description": diag.problem_description, "status": diag.status, "confidence": diag.confidence,
        "safety_level": diag.safety_level, "language": diag.language, "screenshot_count": len((diag.report.screenshots if diag.report else []) or []),
        "created_at": diag.created_at.isoformat() + "Z",
    }


def _parse_json_field(raw: str, expected: type, name: str):
    try:
        value = json.loads(raw) if raw else expected()
    except Exception:
        raise HTTPException(status_code=422, detail={"code": "INVALID_INPUT", "message": f"{name} must be valid JSON."})
    if not isinstance(value, expected):
        raise HTTPException(status_code=422, detail={"code": "INVALID_INPUT", "message": f"{name} has the wrong format."})
    return value


async def _process_images(files: list[UploadFile]) -> list[dict]:
    settings = get_settings()
    if len(files) > settings.max_images_per_diagnostic:
        raise HTTPException(status_code=422, detail={"code": "TOO_MANY_IMAGES", "message": f"Upload up to {settings.max_images_per_diagnostic} images."})
    processed: list[dict] = []
    for upload in files:
        if not upload.filename:
            continue
        raw = await upload.read(settings.max_image_bytes + 1)
        if len(raw) > settings.max_image_bytes:
            raise HTTPException(status_code=413, detail={"code": "IMAGE_TOO_LARGE", "message": "Each image must be 5 MB or smaller."})
        try:
            with Image.open(io.BytesIO(raw)) as probe:
                probe.verify()
            with Image.open(io.BytesIO(raw)) as img:
                # Respect phone camera rotation and keep more detail for accurate visual reading.
                img = ImageOps.exif_transpose(img)
                img = img.convert("RGB")
                img.thumbnail((2048, 2048))
                out = io.BytesIO()
                img.save(out, format="JPEG", quality=88, optimize=True)
                data = out.getvalue()
        except (UnidentifiedImageError, OSError, ValueError):
            raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE", "message": "One uploaded file is not a valid image."})
        processed.append({
            "bytes": data, "mime": "image/jpeg", "original_name": Path(upload.filename).name[:180],
            "sha256": hashlib.sha256(data).hexdigest(),
            "label": Path(upload.filename).stem[:80],
        })
    return processed


def _case_inputs(
    device_model_id: int,
    problem_description: str,
    symptoms: str,
    answers: str,
    language: str,
    db: Session,
) -> tuple[DeviceModel, str, list[str], dict[str, str]]:
    if language not in ("en", "ar"):
        raise HTTPException(status_code=422, detail={"code": "INVALID_LANGUAGE", "message": "Language must be en or ar."})
    model = db.get(DeviceModel, device_model_id)
    if not model or not model.is_supported:
        raise HTTPException(status_code=404, detail={"code": "MODEL_NOT_FOUND", "message": "This device model is not in the supported catalog."})
    symptom_list = _parse_json_field(symptoms, list, "symptoms")
    symptom_list = [str(s).strip()[:120] for s in symptom_list if str(s).strip()][:20]
    answer_map = _parse_json_field(answers, dict, "answers")
    cleaned_answers = {str(k)[:60]: str(v)[:300] for k, v in list(answer_map.items())[:20]}
    return model, problem_description.strip(), symptom_list, cleaned_answers


async def _ai_image_payloads(images: list[UploadFile]) -> tuple[list[dict], list[dict]]:
    processed = await _process_images(images)
    ai_images = [
        {"data_url": "data:image/jpeg;base64," + base64.b64encode(p["bytes"]).decode("ascii"), "label": p["label"]}
        for p in processed
    ]
    return processed, ai_images


@router.post("/clarify")
async def clarify(
    request: Request,
    device_model_id: int = Form(...),
    problem_description: str = Form(..., min_length=10, max_length=4000),
    symptoms: str = Form("[]"),
    answers: str = Form("{}"),
    language: str = Form("en"),
    images: list[UploadFile] = File(default=[]),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return a few focused questions before the diagnosis is generated."""
    enforce_rate_limit(request, "diagnostics.clarify", 24, 3600, user.id)
    model, description, symptom_list, _ = _case_inputs(device_model_id, problem_description, symptoms, answers, language, db)
    _, ai_images = await _ai_image_payloads(images)
    settings = get_settings()
    if not settings.ai_configured:
        raise HTTPException(status_code=503, detail={"code": "AI_NOT_CONFIGURED", "message": "The AI provider is not configured on the backend. Set GEMINI_API_KEY and restart. No questions were generated."})
    try:
        return clarify_questions(db, user.id, model, description, symptom_list, ai_images, language)
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail={"code": "AI_NOT_CONFIGURED", "message": str(exc)})
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail={"code": "AI_PROVIDER_ERROR", "message": str(exc)})


@router.post("/analyze", status_code=201)
async def analyze(
    request: Request,
    device_model_id: int = Form(...),
    problem_description: str = Form(..., min_length=10, max_length=4000),
    symptoms: str = Form("[]"),
    answers: str = Form("{}"),
    clarifications: str = Form("{}"),
    language: str = Form("en"),
    images: list[UploadFile] = File(default=[]),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "diagnostics.analyze", 12, 3600, user.id)
    model, description, symptom_list, cleaned_answers = _case_inputs(device_model_id, problem_description, symptoms, answers, language, db)
    clarification_map = _parse_json_field(clarifications, dict, "clarifications")
    cleaned_clarifications: dict[str, str] = {}
    for q, a in list(clarification_map.items())[:8]:
        question = str(q).strip()[:240]
        answer = str(a).strip()[:600]
        if question and answer:
            cleaned_clarifications[question] = answer

    processed, ai_images = await _ai_image_payloads(images)
    settings = get_settings()
    if not settings.ai_configured:
        raise HTTPException(status_code=503, detail={"code": "AI_NOT_CONFIGURED", "message": "The AI provider is not configured on the backend. Set GEMINI_API_KEY and restart. No diagnosis was generated."})

    try:
        result, used_model = diagnose(db, user.id, model, description, symptom_list, cleaned_answers, ai_images, language, clarifications=cleaned_clarifications)
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail={"code": "AI_NOT_CONFIGURED", "message": str(exc)})
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail={"code": "AI_PROVIDER_ERROR", "message": str(exc)})

    diag = Diagnostic(
        user_id=user.id, device_model_id=model.id, problem_description=description,
        symptoms=symptom_list, answers=cleaned_answers, language=language, status=result["status"],
        ai_status=result.get("ai_status", result["status"]), confidence=result["confidence"], summary=result["summary"],
        safety_level=result["safety_level"], professional_help_required=result["professional_help_required"],
        result=result, model_name=model.name, provider="gemini", model_used=used_model or settings.gemini_model,
    )
    db.add(diag)
    db.flush()
    diag_dir = settings.storage_dir / "diagnostics" / str(diag.id)
    written: list[Path] = []
    try:
        diag_dir.mkdir(parents=True, exist_ok=True)
        for p in processed:
            filename = f"{uuid.uuid4().hex}.jpg"
            path = diag_dir / filename
            path.write_bytes(p["bytes"])
            written.append(path)
            db.add(DiagnosticImage(
                diagnostic_id=diag.id, original_name=p["original_name"], storage_path=f"diagnostics/{diag.id}/{filename}",
                mime_type=p["mime"], size_bytes=len(p["bytes"]), sha256=p["sha256"],
            ))
            result.setdefault("observations", [])
        for obs in result.get("observations", []):
            db.add(DiagnosticObservation(diagnostic_id=diag.id, source=str(obs.get("source", "text"))[:20], detail=str(obs.get("detail", ""))[:4000]))
        db.add(DiagnosticReport(diagnostic_id=diag.id, screenshots=[]))
        record_audit(db, user.id, "diagnostics.created", "diagnostic", str(diag.id), {"model_id": model.id, "status": diag.status, "images": len(processed)})
        db.commit()
    except Exception:
        db.rollback()
        for path in written:
            path.unlink(missing_ok=True)
        shutil.rmtree(diag_dir, ignore_errors=True)
        raise
    db.refresh(diag)
    return serialize_diagnostic(diag)


@router.get("")
def list_diagnostics(
    limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    all_diags = db.scalars(select(Diagnostic).where(Diagnostic.user_id == user.id).order_by(Diagnostic.created_at.desc(), Diagnostic.id.desc())).all()
    page = all_diags[offset: offset + limit]
    return {"diagnostics": [_summarize(d) for d in page], "total": len(all_diags), "limit": limit, "offset": offset}


@router.get("/images/{image_id}")
def get_image(image_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    image = db.get(DiagnosticImage, image_id)
    if not image:
        raise HTTPException(status_code=404, detail={"code": "IMAGE_NOT_FOUND", "message": "Image not found."})
    diag = db.get(Diagnostic, image.diagnostic_id)
    if not diag or diag.user_id != user.id:
        raise HTTPException(status_code=404, detail={"code": "IMAGE_NOT_FOUND", "message": "Image not found."})
    path = get_settings().storage_dir / image.storage_path
    if not path.exists():
        raise HTTPException(status_code=404, detail={"code": "IMAGE_NOT_FOUND", "message": "Image file not found."})
    return FileResponse(path, media_type=image.mime_type, headers={"Cache-Control": "private, max-age=3600"})


@router.get("/{diagnostic_id}")
def get_diagnostic(diagnostic_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_diagnostic(_get_owned(db, user, diagnostic_id))


@router.delete("/{diagnostic_id}")
def delete_diagnostic(diagnostic_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    diag_dir = get_settings().storage_dir / "diagnostics" / str(diag.id)
    record_audit(db, user.id, "diagnostics.deleted", "diagnostic", str(diag.id))
    db.delete(diag)
    db.commit()
    shutil.rmtree(diag_dir, ignore_errors=True)
    return {"message": "Diagnostic deleted."}


@router.post("/{diagnostic_id}/screenshots")
def add_screenshot(diagnostic_id: int, payload: ShareScreenshot, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    report = diag.report
    if not report:
        report = DiagnosticReport(diagnostic_id=diag.id, screenshots=[])
        db.add(report)
        db.flush()
    shots = list(report.screenshots or [])
    if len(shots) >= 4:
        raise HTTPException(status_code=409, detail={"code": "SCREENSHOT_LIMIT", "message": "A report can hold up to 4 3D screenshots."})
    raw = payload.image_data.strip()
    if "," in raw and raw.startswith("data:"):
        header, raw = raw.split(",", 1)
    else:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SCREENSHOT", "message": "Screenshot must be a PNG data URL."})
    try:
        data = base64.b64decode(raw, validate=True)
    except Exception:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SCREENSHOT", "message": "Screenshot data is not valid base64."})
    if len(data) > 6 * 1024 * 1024:
        raise HTTPException(status_code=413, detail={"code": "SCREENSHOT_TOO_LARGE", "message": "Screenshot is too large."})
    try:
        with Image.open(io.BytesIO(data)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            img = img.convert("RGB")
            img.thumbnail((1400, 1400))
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=88, optimize=True)
            jpg = out.getvalue()
    except Exception:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SCREENSHOT", "message": "Screenshot is not a valid image."})
    folder = get_settings().storage_dir / "reports" / str(diag.id)
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"shot-{len(shots) + 1}-{secrets.token_hex(4)}.jpg"
    (folder / filename).write_bytes(jpg)
    shots.append(f"reports/{diag.id}/{filename}")
    report.screenshots = shots
    report.updated_at = utcnow()
    record_audit(db, user.id, "reports.screenshot_added", "diagnostic", str(diag.id), {"index": len(shots) - 1, "caption": payload.caption[:160]})
    db.commit()
    db.refresh(diag)
    return serialize_diagnostic(diag)


@router.delete("/{diagnostic_id}/screenshots/{index}")
def remove_screenshot(diagnostic_id: int, index: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    report = diag.report
    shots = list(report.screenshots or []) if report else []
    if index < 0 or index >= len(shots):
        raise HTTPException(status_code=404, detail={"code": "SCREENSHOT_NOT_FOUND", "message": "Screenshot not found."})
    removed = shots.pop(index)
    report.screenshots = shots
    (get_settings().storage_dir / removed).unlink(missing_ok=True)
    db.commit()
    db.refresh(diag)
    return serialize_diagnostic(diag)


@router.get("/{diagnostic_id}/screenshots/{index}")
def get_screenshot(diagnostic_id: int, index: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    shots = (diag.report.screenshots if diag.report else []) or []
    if index < 0 or index >= len(shots):
        raise HTTPException(status_code=404, detail={"code": "SCREENSHOT_NOT_FOUND", "message": "Screenshot not found."})
    path = get_settings().storage_dir / shots[index]
    if not path.exists():
        raise HTTPException(status_code=404, detail={"code": "SCREENSHOT_NOT_FOUND", "message": "Screenshot file not found."})
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@router.post("/{diagnostic_id}/share")
def share_diagnostic(diagnostic_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    if not diag.share_token:
        diag.share_token = secrets.token_urlsafe(24)
        record_audit(db, user.id, "reports.shared", "diagnostic", str(diag.id))
        db.commit()
    return {"share_token": diag.share_token, "share_path": f"/api/v1/shared/reports/{diag.share_token}"}


@router.delete("/{diagnostic_id}/share")
def revoke_share(diagnostic_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    diag.share_token = None
    record_audit(db, user.id, "reports.share_revoked", "diagnostic", str(diag.id))
    db.commit()
    return {"message": "Sharing disabled."}


@router.get("/{diagnostic_id}/report.pdf")
def report_pdf(diagnostic_id: int, lang: str = Query(default="en", pattern="^(en|ar)$"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    diag = _get_owned(db, user, diagnostic_id)
    if not diag.provider:
        raise HTTPException(status_code=409, detail={"code": "REPORT_UNAVAILABLE", "message": "This report has no AI diagnostic data."})
    if not diag.report:
        diag.report = DiagnosticReport(diagnostic_id=diag.id, screenshots=[])
    try:
        pdf = generate_report_pdf(diag, lang)
    except Exception as exc:
        raise HTTPException(status_code=500, detail={"code": "REPORT_FAILED", "message": "Could not generate the PDF report."})
    diag.report.generated_at = utcnow()
    record_audit(db, user.id, "reports.pdf_exported", "diagnostic", str(diag.id), {"language": lang})
    db.commit()
    filename = f"SMART-FIX-3D-report-{diag.id:06d}-{lang}.pdf"
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ---------- Public read-only shared report ----------
def _by_share_token(db: Session, token: str) -> Diagnostic:
    diag = db.scalar(select(Diagnostic).where(Diagnostic.share_token == token))
    if not diag or not token or len(token) < 16:
        raise HTTPException(status_code=404, detail={"code": "SHARED_REPORT_NOT_FOUND", "message": "This shared report is not available."})
    return diag


@shared_router.get("/reports/{token}")
def get_shared_report(token: str, db: Session = Depends(get_db)):
    diag = _by_share_token(db, token)
    shots = (diag.report.screenshots if diag.report else []) or []
    return {
        "report_number": f"SF3D-{diag.id:06d}", "created_at": diag.created_at.isoformat() + "Z",
        "model_name": diag.model_name, "manufacturer": diag.model.manufacturer.name if diag.model and diag.model.manufacturer else "",
        "version": diag.model.version if diag.model else "", "language": diag.language,
        "problem_description": diag.problem_description, "symptoms": diag.symptoms or [], "status": diag.status,
        "confidence": diag.confidence, "summary": diag.summary, "safety_level": diag.safety_level,
        "professional_help_required": diag.professional_help_required, "result": diag.result or {},
        "screenshots": [f"/api/v1/shared/reports/{token}/screenshots/{i}" for i in range(len(shots))],
    }


@shared_router.get("/reports/{token}/screenshots/{index}")
def get_shared_screenshot(token: str, index: int, db: Session = Depends(get_db)):
    diag = _by_share_token(db, token)
    shots = (diag.report.screenshots if diag.report else []) or []
    if index < 0 or index >= len(shots):
        raise HTTPException(status_code=404, detail={"code": "SCREENSHOT_NOT_FOUND", "message": "Screenshot not found."})
    path = get_settings().storage_dir / shots[index]
    if not path.exists():
        raise HTTPException(status_code=404, detail={"code": "SCREENSHOT_NOT_FOUND", "message": "Screenshot file not found."})
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=300"})
