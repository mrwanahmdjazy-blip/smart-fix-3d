from __future__ import annotations

import hashlib
import json

from sqlalchemy.orm import Session

from .config import get_settings
from .models import (
    AssetVersion, Component, Device, DeviceModel, Manufacturer, Profile,
    ThreeDAsset, User,
)
from .security import hash_password
from .seed_data import COMPONENTS_DRAFT
from .seed_knowledge import seed_knowledge

CATEGORIES = [
    {"slug": "smartphone", "name_en": "Smartphones", "name_ar": "الهواتف الذكية", "icon": "smartphone", "sort": 1,
     "description_en": "Display, battery, charging, camera and board diagnostics for supported phone models.",
     "description_ar": "تشخيص الشاشة والبطارية والشحن والكاميرا واللوحة لطرازات الهواتف المدعومة.",
     "asset": "smartphone", "asset_name": "Smartphone - representative educational model", "preview": "/static/previews/smartphone.png"},
    {"slug": "laptop", "name_en": "Computers & Laptops", "name_ar": "الحواسيب والحواسيب المحمولة", "icon": "laptop", "sort": 2,
     "description_en": "Thermal, power, storage and display diagnostics for supported laptop models.",
     "description_ar": "تشخيص الحرارة والطاقة والتخزين والشاشة لطرازات الحواسيب المحمولة المدعومة.",
     "asset": "laptop", "asset_name": "Laptop - representative educational model", "preview": "/static/previews/laptop.png"},
    {"slug": "car", "name_en": "Cars", "name_ar": "السيارات", "icon": "car", "sort": 3,
     "description_en": "Cooling, electrical, braking and drivetrain guidance for supported sedan model ranges.",
     "description_ar": "إرشادات التبريد والكهرباء والفرامل وناقل الحركة لنطاقات طرازات السيدان المدعومة.",
     "asset": "car", "asset_name": "Sedan - representative educational model", "preview": "/static/previews/car.png"},
    {"slug": "refrigerator", "name_en": "Household Appliances", "name_ar": "الأجهزة المنزلية", "icon": "appliance", "sort": 4,
     "description_en": "Refrigeration diagnostics for supported refrigerator models. Other appliances are not yet in the catalog.",
     "description_ar": "تشخيص التبريد لطرازات الثلاجات المدعومة. الأجهزة الأخرى ليست في الكتالوج بعد.",
     "asset": "refrigerator", "asset_name": "Refrigerator - representative educational model", "preview": "/static/previews/refrigerator.png"},
]

MANUFACTURERS = [
    "Apple", "Samsung", "Google", "Dell", "Lenovo", "HP", "Toyota", "Honda", "Hyundai", "LG", "Whirlpool",
    "Xiaomi", "OnePlus", "Huawei", "ASUS", "Acer", "Microsoft", "Nissan", "Kia", "Frigidaire", "Bosch", "Haier",
]

MODELS = [
    {"cat": "smartphone", "mfr": "Apple", "name": "iPhone 13", "slug": "apple-iphone-13", "version": "6.1-inch", "year": 2021},
    {"cat": "smartphone", "mfr": "Samsung", "name": "Galaxy S21 5G", "slug": "samsung-galaxy-s21-5g", "version": "SM-G991B", "year": 2021},
    {"cat": "smartphone", "mfr": "Google", "name": "Pixel 6", "slug": "google-pixel-6", "version": "GB7N6", "year": 2021},
    {"cat": "laptop", "mfr": "Dell", "name": "XPS 13 9310", "slug": "dell-xps-13-9310", "version": "9310", "year": 2020},
    {"cat": "laptop", "mfr": "Lenovo", "name": "ThinkPad T14 Gen 2", "slug": "lenovo-thinkpad-t14-gen-2", "version": "Intel", "year": 2021},
    {"cat": "car", "mfr": "Toyota", "name": "Corolla", "slug": "toyota-corolla-2018-2021", "version": "2018-2021", "year": 2020},
    {"cat": "car", "mfr": "Honda", "name": "Civic", "slug": "honda-civic-2019-2021", "version": "2019-2021", "year": 2020},
    {"cat": "refrigerator", "mfr": "Samsung", "name": "RF28R7201SR", "slug": "samsung-rf28r7201sr", "version": "RF28R7201SR", "year": 2020},
    {"cat": "refrigerator", "mfr": "LG", "name": "LRFXS2503S", "slug": "lg-lrfxs2503s", "version": "LRFXS2503S", "year": None},
    {"cat": "smartphone", "mfr": "Apple", "name": "iPhone 14", "slug": "apple-iphone-14", "version": "6.1-inch", "year": 2022},
    {"cat": "smartphone", "mfr": "Samsung", "name": "Galaxy S23 5G", "slug": "samsung-galaxy-s23-5g", "version": "SM-S911B", "year": 2023},
    {"cat": "laptop", "mfr": "HP", "name": "EliteBook 840 G8", "slug": "hp-elitebook-840-g8", "version": "840 G8", "year": 2021},
    {"cat": "car", "mfr": "Hyundai", "name": "Elantra", "slug": "hyundai-elantra-2021-2023", "version": "2021-2023", "year": 2022},
    {"cat": "refrigerator", "mfr": "Whirlpool", "name": "WRS325SDHZ", "slug": "whirlpool-wrs325sdhz", "version": "WRS325SDHZ", "year": 2020},
    {"cat": "smartphone", "mfr": "Apple", "name": "iPhone 15", "slug": "apple-iphone-15", "version": "6.1-inch", "year": 2023},
    {"cat": "smartphone", "mfr": "Apple", "name": "iPhone 15 Pro", "slug": "apple-iphone-15-pro", "version": "6.1-inch", "year": 2023},
    {"cat": "smartphone", "mfr": "Apple", "name": "iPhone 16", "slug": "apple-iphone-16", "version": "6.1-inch", "year": 2024},
    {"cat": "smartphone", "mfr": "Samsung", "name": "Galaxy S24 5G", "slug": "samsung-galaxy-s24-5g", "version": "SM-S921B", "year": 2024},
    {"cat": "smartphone", "mfr": "Samsung", "name": "Galaxy A54 5G", "slug": "samsung-galaxy-a54-5g", "version": "SM-A546B", "year": 2023},
    {"cat": "smartphone", "mfr": "Google", "name": "Pixel 7", "slug": "google-pixel-7", "version": "GVU6C", "year": 2022},
    {"cat": "smartphone", "mfr": "Google", "name": "Pixel 8", "slug": "google-pixel-8", "version": "GKWS6", "year": 2023},
    {"cat": "smartphone", "mfr": "Xiaomi", "name": "Redmi Note 13", "slug": "xiaomi-redmi-note-13", "version": "2312DRAABC", "year": 2024},
    {"cat": "smartphone", "mfr": "OnePlus", "name": "11 5G", "slug": "oneplus-11-5g", "version": "CPH2449", "year": 2023},
    {"cat": "smartphone", "mfr": "Huawei", "name": "P30", "slug": "huawei-p30", "version": "ELE-L29", "year": 2019},
    {"cat": "laptop", "mfr": "Apple", "name": "MacBook Air M2", "slug": "apple-macbook-air-m2", "version": "13-inch", "year": 2022},
    {"cat": "laptop", "mfr": "Apple", "name": "MacBook Pro 14 M3", "slug": "apple-macbook-pro-14-m3", "version": "14-inch", "year": 2023},
    {"cat": "laptop", "mfr": "Dell", "name": "XPS 15 9520", "slug": "dell-xps-15-9520", "version": "9520", "year": 2022},
    {"cat": "laptop", "mfr": "Lenovo", "name": "IdeaPad 5 15", "slug": "lenovo-ideapad-5-15", "version": "15ITL05", "year": 2021},
    {"cat": "laptop", "mfr": "HP", "name": "Pavilion 15", "slug": "hp-pavilion-15", "version": "15-eg1xxx", "year": 2021},
    {"cat": "laptop", "mfr": "ASUS", "name": "VivoBook 15", "slug": "asus-vivobook-15", "version": "X512", "year": 2021},
    {"cat": "laptop", "mfr": "Acer", "name": "Aspire 5", "slug": "acer-aspire-5", "version": "A515", "year": 2021},
    {"cat": "laptop", "mfr": "Microsoft", "name": "Surface Laptop 5", "slug": "microsoft-surface-laptop-5", "version": "13.5-inch", "year": 2022},
    {"cat": "car", "mfr": "Toyota", "name": "Camry", "slug": "toyota-camry-2018-2024", "version": "2018-2024", "year": 2021},
    {"cat": "car", "mfr": "Toyota", "name": "Yaris", "slug": "toyota-yaris-2020-2023", "version": "2020-2023", "year": 2022},
    {"cat": "car", "mfr": "Honda", "name": "Accord", "slug": "honda-accord-2018-2022", "version": "2018-2022", "year": 2020},
    {"cat": "car", "mfr": "Nissan", "name": "Altima", "slug": "nissan-altima-2019-2023", "version": "2019-2023", "year": 2021},
    {"cat": "car", "mfr": "Kia", "name": "Cerato", "slug": "kia-cerato-2019-2023", "version": "2019-2023", "year": 2021},
    {"cat": "car", "mfr": "Hyundai", "name": "Sonata", "slug": "hyundai-sonata-2020-2023", "version": "2020-2023", "year": 2021},
    {"cat": "refrigerator", "mfr": "Samsung", "name": "RF23M8070SR", "slug": "samsung-rf23m8070sr", "version": "RF23M8070SR", "year": 2019},
    {"cat": "refrigerator", "mfr": "LG", "name": "LRFWS2906S", "slug": "lg-lrfws2906s", "version": "LRFWS2906S", "year": 2021},
    {"cat": "refrigerator", "mfr": "Whirlpool", "name": "WRF535SWHZ", "slug": "whirlpool-wrf535swhz", "version": "WRF535SWHZ", "year": 2020},
    {"cat": "refrigerator", "mfr": "Frigidaire", "name": "FFHT1425VV", "slug": "frigidaire-ffht1425vv", "version": "FFHT1425VV", "year": 2021},
    {"cat": "refrigerator", "mfr": "Bosch", "name": "B36CD50SNS", "slug": "bosch-b36cd50sns", "version": "B36CD50SNS", "year": 2020},
    {"cat": "refrigerator", "mfr": "Haier", "name": "HRF-521Y", "slug": "haier-hrf-521y", "version": "HRF-521Y", "year": 2022},
]


def slugify(text: str) -> str:
    return "".join(c.lower() if c.isalnum() else "-" for c in text).strip("-").replace("--", "-")


def seed_catalog(db: Session) -> None:
    settings = get_settings()
    manifest_path = settings.static_dir / "asset_manifest.json"
    manifest = {}
    if manifest_path.exists():
        manifest = {item["slug"]: item for item in json.loads(manifest_path.read_text(encoding="utf-8"))}

    devices: dict[str, Device] = {}
    for item in CATEGORIES:
        device = db.query(Device).filter(Device.slug == item["slug"]).first()
        if not device:
            device = Device(
                slug=item["slug"], name_en=item["name_en"], name_ar=item["name_ar"],
                description_en=item["description_en"], description_ar=item["description_ar"],
                icon=item["icon"], sort_order=item["sort"],
            )
            db.add(device)
            db.flush()
        devices[item["slug"]] = device

    manufacturers: dict[str, Manufacturer] = {}
    for name in MANUFACTURERS:
        mfr = db.query(Manufacturer).filter(Manufacturer.name == name).first()
        if not mfr:
            mfr = Manufacturer(name=name, slug=slugify(name))
            db.add(mfr)
            db.flush()
        manufacturers[name] = mfr

    asset_license = "Proprietary - SMART FIX 3D original educational asset"
    for item in MODELS:
        slug = item["slug"]
        cat_device = devices[item["cat"]]
        info = manifest.get(slug, {})
        meta = {
            "nodes": info.get("nodes", []), "polygons": info.get("polygons", 0),
            "vertices": info.get("vertices", 0), "representative": True,
            "note_en": "Representative educational model of this model family. It is not manufacturer CAD and may not match every internal layout.",
            "note_ar": "نموذج تعليمي تمثيلي لعائلة هذا الطراز. ليس رسومات هندسية من الشركة المصنعة وقد لا يطابق كل ترتيب داخلي.",
            "component_roles": {c["slug"]: c["role"] for c in COMPONENTS_DRAFT[item["cat"]]},
        }
        asset = db.query(ThreeDAsset).filter(ThreeDAsset.asset_uid == f"sf3d-{slug}-v1").first()
        if not asset:
            asset = ThreeDAsset(
                asset_uid=f"sf3d-{slug}-v1", category_id=cat_device.id,
                name=f"{item['mfr']} {item['name']} - representative educational model",
                file_url=f"/static/models/{slug}.glb", preview_url=f"/static/previews/{slug}.png",
                version="1.0.0", license=asset_license, is_representative=True, asset_metadata=meta,
                animations=[{"name": "exploded-view", "type": "runtime", "description": "Animated in the viewer by moving components away from the center."}],
            )
            db.add(asset)
            db.flush()
        else:
            asset.category_id = cat_device.id
            asset.name = f"{item['mfr']} {item['name']} - representative educational model"
            asset.file_url = f"/static/models/{slug}.glb"
            asset.preview_url = f"/static/previews/{slug}.png"
            asset.asset_metadata = meta
        checksum = info.get("sha256", hashlib.sha256(b"").hexdigest())
        polygons = int(info.get("polygons", 0))
        latest = db.query(AssetVersion).filter(AssetVersion.asset_id == asset.id).order_by(AssetVersion.id.desc()).first()
        if latest:
            latest.file_url = asset.file_url
            latest.checksum_sha256 = checksum
            latest.polygon_count = polygons
        else:
            db.add(AssetVersion(
                asset_id=asset.id, version="1.0.0", file_url=asset.file_url,
                checksum_sha256=checksum, polygon_count=polygons,
                notes="Generated by scripts/generate_models.py with named inspection components.",
            ))

        model = db.query(DeviceModel).filter(DeviceModel.slug == slug).first()
        if not model:
            notes_en = (
                "Supported by SMART FIX 3D for educational diagnosis. The 3D asset is a representative "
                "educational model of this model family, not manufacturer CAD. Only this listed model is covered."
            )
            notes_ar = (
                "مدعوم في SMART FIX 3D للتشخيص التعليمي. النموذج ثلاثي الأبعاد تمثيلي تعليمي لعائلة هذا الطراز وليس رسومات الشركة المصنعة. "
                "الطراز المذكور فقط هو المشمول."
            )
            model = DeviceModel(
                category_id=cat_device.id, manufacturer_id=manufacturers[item["mfr"]].id,
                asset_id=asset.id, name=item["name"], slug=slug, version=item["version"],
                release_year=item["year"], is_supported=True, notes_en=notes_en, notes_ar=notes_ar,
            )
            db.add(model)
            db.flush()
            for order, comp in enumerate(COMPONENTS_DRAFT[item["cat"]]):
                db.add(Component(
                    category_id=cat_device.id, device_model_id=model.id, slug=comp["slug"],
                    node_name=comp["node_name"], name_en=comp["name_en"], name_ar=comp["name_ar"],
                    description_en=comp["description_en"], description_ar=comp["description_ar"],
                    specs=comp["specs"], safety_tags=comp["safety_tags"], related_slugs=comp["related_slugs"],
                    sort_order=order,
                ))
        else:
            model.asset_id = asset.id
        asset.device_model_id = model.id
        asset.manufacturer_id = model.manufacturer_id

    # Remove the old category-wide shared assets once every model has its own asset.
    legacy_uids = [f"sf3d-{slug}-v1" for slug in ("smartphone", "laptop", "car", "refrigerator")]
    for legacy in db.query(ThreeDAsset).filter(ThreeDAsset.asset_uid.in_(legacy_uids)).all():
        if not db.query(DeviceModel).filter(DeviceModel.asset_id == legacy.id).first():
            db.query(AssetVersion).filter(AssetVersion.asset_id == legacy.id).delete()
            db.delete(legacy)
    db.flush()

    _sync_original_components(db)
    _sync_category_components(db)
    seed_knowledge(db)
    _seed_admin(db)
    db.commit()


# Newer models that must reuse the exact components and 3D build of an original model.
ORIGINAL_BUILD = {
    "apple-iphone-15": "apple-iphone-13",
    "apple-iphone-16": "apple-iphone-13",
    "samsung-galaxy-s24-5g": "apple-iphone-13",
    "google-pixel-8": "apple-iphone-13",
    "xiaomi-redmi-note-13": "apple-iphone-13",
    "apple-macbook-air-m2": "dell-xps-13-9310",
    "dell-xps-15-9520": "dell-xps-13-9310",
    "toyota-camry-2018-2024": "toyota-corolla-2018-2021",
    "honda-accord-2018-2022": "toyota-corolla-2018-2021",
    "samsung-rf23m8070sr": "samsung-rf28r7201sr",
}


def _sync_original_components(db: Session) -> None:
    """Make the selected newer models use the same components and asset as their original model."""
    db.flush()
    for target_slug, source_slug in ORIGINAL_BUILD.items():
        target = db.query(DeviceModel).filter(DeviceModel.slug == target_slug).first()
        source = db.query(DeviceModel).filter(DeviceModel.slug == source_slug).first()
        if not target or not source:
            continue
        source_comps = db.query(Component).filter(Component.device_model_id == source.id).order_by(Component.sort_order).all()
        existing = {c.slug: c for c in db.query(Component).filter(Component.device_model_id == target.id).all()}
        source_slugs = set()
        for order, comp in enumerate(source_comps):
            source_slugs.add(comp.slug)
            row = existing.get(comp.slug)
            if not row:
                row = Component(category_id=target.category_id, device_model_id=target.id, slug=comp.slug)
                db.add(row)
            row.node_name = comp.node_name
            row.name_en = comp.name_en
            row.name_ar = comp.name_ar
            row.description_en = comp.description_en
            row.description_ar = comp.description_ar
            row.specs = comp.specs
            row.safety_tags = comp.safety_tags
            row.related_slugs = comp.related_slugs
            row.sort_order = order
        for slug, row in existing.items():
            if slug not in source_slugs:
                db.delete(row)


def _sync_category_components(db: Session) -> None:
    """Add newly introduced catalog components to existing models and keep catalog order."""
    db.flush()
    for item in MODELS:
        model = db.query(DeviceModel).filter(DeviceModel.slug == item["slug"]).first()
        if not model:
            continue
        rows = {c.slug: c for c in db.query(Component).filter(Component.device_model_id == model.id).all()}
        for order, comp in enumerate(COMPONENTS_DRAFT[item["cat"]]):
            row = rows.get(comp["slug"])
            if not row:
                row = Component(
                    category_id=model.category_id, device_model_id=model.id, slug=comp["slug"],
                    node_name=comp["node_name"], name_en=comp["name_en"], name_ar=comp["name_ar"],
                    description_en=comp["description_en"], description_ar=comp["description_ar"],
                    specs=comp["specs"], safety_tags=comp["safety_tags"], related_slugs=comp["related_slugs"],
                )
                db.add(row)
            row.sort_order = order


def _seed_admin(db: Session) -> None:
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password:
        return
    email = settings.admin_email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        if existing.role != "admin":
            existing.role = "admin"
        return
    user = User(email=email, password_hash=hash_password(settings.admin_password), role="admin", email_verified=True, is_active=True)
    db.add(user)
    db.flush()
    db.add(Profile(user_id=user.id, full_name="admin", language="en"))
