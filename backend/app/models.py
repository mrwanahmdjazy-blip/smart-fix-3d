from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .crypto import EncryptedJSON, EncryptedText
from .db import Base


def utcnow() -> datetime:
    """Naive UTC timestamp. All database timestamps are stored in UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=new_uuid)
    email = Column(String(320), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # user | admin
    is_active = Column(Boolean, nullable=False, default=True)
    email_verified = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")


class Profile(Base):
    __tablename__ = "profiles"
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    full_name = Column(EncryptedText, nullable=False, default="")
    language = Column(String(5), nullable=False, default="en")
    country = Column(EncryptedText, nullable=False, default="")
    notifications_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="profile")


class Device(Base):
    """Device category (smartphones, computers, cars, appliances)."""
    __tablename__ = "devices"
    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String(60), unique=True, nullable=False)
    name_en = Column(String(120), nullable=False)
    name_ar = Column(String(120), nullable=False)
    description_en = Column(Text, nullable=False, default="")
    description_ar = Column(Text, nullable=False, default="")
    icon = Column(String(40), nullable=False, default="cpu")
    sort_order = Column(Integer, nullable=False, default=0)


class Manufacturer(Base):
    __tablename__ = "manufacturers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(120), unique=True, nullable=False)
    slug = Column(String(120), unique=True, nullable=False)
    country = Column(String(80), nullable=False, default="")


class ThreeDAsset(Base):
    __tablename__ = "three_d_assets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_uid = Column(String(80), unique=True, nullable=False)
    category_id = Column(Integer, ForeignKey("devices.id", ondelete="RESTRICT"), nullable=False, index=True)
    manufacturer_id = Column(Integer, ForeignKey("manufacturers.id", ondelete="SET NULL"), nullable=True)
    device_model_id = Column(Integer, ForeignKey("device_models.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(160), nullable=False)
    file_url = Column(String(500), nullable=False)
    preview_url = Column(String(500), nullable=False, default="")
    version = Column(String(20), nullable=False, default="1.0.0")
    license = Column(String(160), nullable=False, default="Proprietary - SMART FIX 3D original educational asset")
    license_url = Column(String(500), nullable=False, default="")
    is_representative = Column(Boolean, nullable=False, default=True)
    asset_metadata = Column(JSON, nullable=False, default=dict)
    animations = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class AssetVersion(Base):
    __tablename__ = "asset_versions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("three_d_assets.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(String(20), nullable=False)
    file_url = Column(String(500), nullable=False)
    checksum_sha256 = Column(String(64), nullable=False)
    polygon_count = Column(Integer, nullable=False, default=0)
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow)


class DeviceModel(Base):
    __tablename__ = "device_models"
    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("devices.id", ondelete="RESTRICT"), nullable=False, index=True)
    manufacturer_id = Column(Integer, ForeignKey("manufacturers.id", ondelete="RESTRICT"), nullable=False, index=True)
    asset_id = Column(Integer, ForeignKey("three_d_assets.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(160), nullable=False)
    slug = Column(String(180), unique=True, nullable=False)
    version = Column(String(80), nullable=False, default="")
    release_year = Column(Integer, nullable=True)
    is_supported = Column(Boolean, nullable=False, default=True)
    notes_en = Column(Text, nullable=False, default="")
    notes_ar = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow)

    category = relationship("Device")
    manufacturer = relationship("Manufacturer")
    asset = relationship("ThreeDAsset", foreign_keys=[asset_id])


class Component(Base):
    __tablename__ = "components"
    __table_args__ = (UniqueConstraint("device_model_id", "slug", name="uq_component_model_slug"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("devices.id", ondelete="RESTRICT"), nullable=False, index=True)
    device_model_id = Column(Integer, ForeignKey("device_models.id", ondelete="CASCADE"), nullable=False, index=True)
    slug = Column(String(80), nullable=False)
    node_name = Column(String(120), nullable=False)
    name_en = Column(String(160), nullable=False)
    name_ar = Column(String(160), nullable=False)
    description_en = Column(Text, nullable=False, default="")
    description_ar = Column(Text, nullable=False, default="")
    specs = Column(JSON, nullable=False, default=dict)
    safety_tags = Column(JSON, nullable=False, default=list)
    related_slugs = Column(JSON, nullable=False, default=list)
    sort_order = Column(Integer, nullable=False, default=0)


class Diagnostic(Base):
    __tablename__ = "diagnostics"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_model_id = Column(Integer, ForeignKey("device_models.id", ondelete="RESTRICT"), nullable=False)
    problem_description = Column(EncryptedText, nullable=False)
    symptoms = Column(EncryptedJSON, nullable=False, default=list)
    answers = Column(EncryptedJSON, nullable=False, default=dict)
    language = Column(String(5), nullable=False, default="en")
    status = Column(String(20), nullable=False)  # confirmed | likely | uncertain
    confidence = Column(Float, nullable=False, default=0.0)
    ai_status = Column(String(20), nullable=False, default="likely")
    summary = Column(EncryptedText, nullable=False, default="")
    safety_level = Column(String(20), nullable=False, default="normal")
    professional_help_required = Column(Boolean, nullable=False, default=False)
    result = Column(EncryptedJSON, nullable=False, default=dict)
    model_name = Column(String(160), nullable=False, default="")
    provider = Column(String(40), nullable=False, default="")
    model_used = Column(String(80), nullable=False, default="")
    share_token = Column(String(80), unique=True, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    model = relationship("DeviceModel")
    images = relationship("DiagnosticImage", back_populates="diagnostic", cascade="all, delete-orphan", order_by="DiagnosticImage.id")
    observations = relationship("DiagnosticObservation", back_populates="diagnostic", cascade="all, delete-orphan")
    report = relationship("DiagnosticReport", back_populates="diagnostic", uselist=False, cascade="all, delete-orphan")


class DiagnosticImage(Base):
    __tablename__ = "diagnostic_images"
    id = Column(Integer, primary_key=True, autoincrement=True)
    diagnostic_id = Column(Integer, ForeignKey("diagnostics.id", ondelete="CASCADE"), nullable=False, index=True)
    original_name = Column(String(255), nullable=False, default="")
    storage_path = Column(String(500), nullable=False)
    mime_type = Column(String(40), nullable=False, default="image/jpeg")
    size_bytes = Column(Integer, nullable=False, default=0)
    sha256 = Column(String(64), nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow)

    diagnostic = relationship("Diagnostic", back_populates="images")


class DiagnosticObservation(Base):
    __tablename__ = "diagnostic_observations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    diagnostic_id = Column(Integer, ForeignKey("diagnostics.id", ondelete="CASCADE"), nullable=False, index=True)
    source = Column(String(20), nullable=False)  # text | image | knowledge
    detail = Column(EncryptedText, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)

    diagnostic = relationship("Diagnostic", back_populates="observations")


class DiagnosticReport(Base):
    __tablename__ = "diagnostic_reports"
    id = Column(Integer, primary_key=True, autoincrement=True)
    diagnostic_id = Column(Integer, ForeignKey("diagnostics.id", ondelete="CASCADE"), nullable=False, unique=True)
    screenshots = Column(JSON, nullable=False, default=list)  # relative storage paths
    generated_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    diagnostic = relationship("Diagnostic", back_populates="report")


class KnowledgeArticle(Base):
    __tablename__ = "knowledge_articles"
    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String(160), unique=True, nullable=False)
    category = Column(String(60), nullable=False, default="general", index=True)
    title_en = Column(String(240), nullable=False)
    title_ar = Column(String(240), nullable=False)
    summary_en = Column(Text, nullable=False, default="")
    summary_ar = Column(Text, nullable=False, default="")
    body_en = Column(Text, nullable=False, default="")
    body_ar = Column(Text, nullable=False, default="")
    tags = Column(JSON, nullable=False, default=list)
    published = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    references = relationship("KnowledgeReference", back_populates="article", cascade="all, delete-orphan")


class KnowledgeReference(Base):
    __tablename__ = "knowledge_references"
    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("knowledge_articles.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(300), nullable=False)
    publisher = Column(String(160), nullable=False, default="")
    url = Column(String(600), nullable=False)
    accessed_at = Column(String(40), nullable=False, default="")

    article = relationship("KnowledgeArticle", back_populates="references")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("user_id", "dedupe_key", name="uq_notification_dedupe"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(40), nullable=False)
    title_en = Column(String(200), nullable=False)
    title_ar = Column(String(200), nullable=False)
    body_en = Column(Text, nullable=False)
    body_ar = Column(Text, nullable=False)
    dedupe_key = Column(String(120), nullable=False)
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)


class UserFavorite(Base):
    __tablename__ = "user_favorites"
    __table_args__ = (UniqueConstraint("user_id", "device_model_id", name="uq_favorite_user_model"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_model_id = Column(Integer, ForeignKey("device_models.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class SavedDevice(Base):
    __tablename__ = "saved_devices"
    __table_args__ = (UniqueConstraint("user_id", "device_model_id", name="uq_saved_user_model"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_model_id = Column(Integer, ForeignKey("device_models.id", ondelete="CASCADE"), nullable=False)
    nickname = Column(EncryptedText, nullable=False, default="")
    serial_note = Column(EncryptedText, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow)


class BugReport(Base):
    __tablename__ = "bug_reports"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(20), nullable=False, default="bug")  # bug | suggestion | other
    title = Column(EncryptedText, nullable=False)
    description = Column(EncryptedText, nullable=False)
    page = Column(String(200), nullable=False, default="")
    status = Column(String(20), nullable=False, default="open", index=True)  # open | in_review | resolved | closed
    admin_note = Column(EncryptedText, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    resolved_at = Column(DateTime, nullable=True)


class AIUsageLog(Base):
    __tablename__ = "ai_usage_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    endpoint = Column(String(60), nullable=False)
    provider = Column(String(40), nullable=False, default="gemini")
    model = Column(String(80), nullable=False, default="")
    status = Column(String(20), nullable=False, default="ok")
    input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    latency_ms = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(80), nullable=False, index=True)
    entity = Column(String(80), nullable=False, default="")
    entity_id = Column(String(80), nullable=False, default="")
    detail = Column(JSON, nullable=False, default=dict)
    ip_address = Column(String(64), nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)
