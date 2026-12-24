from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Component, Device, DeviceModel, ThreeDAsset

router = APIRouter(prefix="/catalog", tags=["catalog"])


def serialize_component(c: Component) -> dict[str, Any]:
    return {
        "id": c.id, "slug": c.slug, "node_name": c.node_name, "name_en": c.name_en, "name_ar": c.name_ar,
        "description_en": c.description_en, "description_ar": c.description_ar, "specs": c.specs or {},
        "safety_tags": c.safety_tags or [], "related_slugs": c.related_slugs or [],
    }


def serialize_asset(a: ThreeDAsset | None) -> dict[str, Any] | None:
    if not a:
        return None
    return {
        "id": a.id, "asset_uid": a.asset_uid, "name": a.name, "file_url": a.file_url, "preview_url": a.preview_url,
        "version": a.version, "license": a.license, "is_representative": a.is_representative,
        "asset_metadata": a.asset_metadata or {}, "animations": a.animations or [],
    }


def serialize_model(db: Session, m: DeviceModel) -> dict[str, Any]:
    comps = db.scalars(select(Component).where(Component.device_model_id == m.id).order_by(Component.sort_order)).all()
    return {
        "id": m.id, "name": m.name, "slug": m.slug, "version": m.version, "release_year": m.release_year,
        "is_supported": m.is_supported, "manufacturer_id": m.manufacturer_id,
        "manufacturer_name": m.manufacturer.name if m.manufacturer else "",
        "category_id": m.category_id, "category_slug": m.category.slug if m.category else "",
        "notes_en": m.notes_en, "notes_ar": m.notes_ar, "asset": serialize_asset(m.asset),
        "components": [serialize_component(c) for c in comps],
        "repair_path": {"name": "model", "id": m.id},
    }


def serialize_category(db: Session, d: Device) -> dict[str, Any]:
    models = db.scalars(select(DeviceModel).where(DeviceModel.category_id == d.id, DeviceModel.is_supported.is_(True)).order_by(DeviceModel.id)).all()
    return {
        "id": d.id, "slug": d.slug, "name_en": d.name_en, "name_ar": d.name_ar,
        "description_en": d.description_en, "description_ar": d.description_ar, "icon": d.icon,
        "models": [serialize_model(db, m) for m in models],
    }


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    devices = db.scalars(select(Device).order_by(Device.sort_order)).all()
    return {"categories": [serialize_category(db, d) for d in devices]}


@router.get("/categories/{slug}")
def get_category(slug: str, db: Session = Depends(get_db)):
    device = db.scalar(select(Device).where(Device.slug == slug))
    if not device:
        raise HTTPException(status_code=404, detail={"code": "CATEGORY_NOT_FOUND", "message": "Device category not found."})
    return serialize_category(db, device)


@router.get("/models/{model_id}")
def get_model(model_id: int, db: Session = Depends(get_db)):
    model = db.get(DeviceModel, model_id)
    if not model or not model.is_supported:
        raise HTTPException(status_code=404, detail={"code": "MODEL_NOT_FOUND", "message": "This device model is not in the supported catalog."})
    return serialize_model(db, model)


@router.get("/search")
def search_catalog(q: str = Query(default="", max_length=80), limit: int = Query(default=12, ge=1, le=30), db: Session = Depends(get_db)):
    term = q.strip().lower()
    models = db.scalars(select(DeviceModel).where(DeviceModel.is_supported.is_(True))).all()
    results = []
    for m in models:
        hay = " ".join([m.name, m.version or "", m.manufacturer.name if m.manufacturer else "", m.category.name_en if m.category else "", m.category.name_ar if m.category else ""]).lower()
        if not term or term in hay:
            results.append({
                "id": m.id, "name": m.name, "manufacturer": m.manufacturer.name if m.manufacturer else "",
                "category_slug": m.category.slug if m.category else "", "category_name_en": m.category.name_en if m.category else "",
                "category_name_ar": m.category.name_ar if m.category else "", "version": m.version,
                "preview_url": m.asset.preview_url if m.asset else "",
            })
        if len(results) >= limit:
            break
    return {"results": results, "query": q}
