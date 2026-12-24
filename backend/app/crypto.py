from __future__ import annotations

import base64
import json
import logging
import os
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from .config import BACKEND_DIR, get_settings

logger = logging.getLogger("smartfix.crypto")

PREFIX = "enc:v1:"
_NONCE_BYTES = 12
_key_cache: bytes | None = None


def _derive(material: str) -> bytes:
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"smartfix3d-field-encryption-v1",
        info=b"aes-256-gcm",
    ).derive(material.encode("utf-8"))


def _load_key() -> bytes:
    """Return the 32-byte AES-256 key.

    Order: DATA_ENCRYPTION_KEY env, then a key derived from JWT_SECRET, then a random
    key stored in backend/.data_encryption_key (created with owner-only permissions).
    """
    global _key_cache
    if _key_cache is not None:
        return _key_cache
    settings = get_settings()
    configured = settings.data_encryption_key.strip()
    if configured:
        _key_cache = _derive(configured)
        return _key_cache
    jwt_secret = settings.jwt_secret.strip()
    if jwt_secret:
        logger.warning("DATA_ENCRYPTION_KEY is not set. Deriving the field key from JWT_SECRET. Set a separate DATA_ENCRYPTION_KEY in production.")
        _key_cache = _derive("jwt-fallback:" + jwt_secret)
        return _key_cache
    key_file = BACKEND_DIR / ".data_encryption_key"
    raw = ""
    if key_file.exists():
        raw = key_file.read_text(encoding="utf-8").strip()
    if not raw:
        raw = secrets.token_urlsafe(48)
        try:
            fd = os.open(str(key_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(raw)
        except FileExistsError:
            raw = key_file.read_text(encoding="utf-8").strip()
        logger.warning("DATA_ENCRYPTION_KEY is not set. Generated a local key file at %s. Set DATA_ENCRYPTION_KEY in production.", key_file)
    _key_cache = _derive(raw)
    return _key_cache


def encrypt_text(value: str) -> str:
    data = value.encode("utf-8")
    nonce = secrets.token_bytes(_NONCE_BYTES)
    sealed = AESGCM(_load_key()).encrypt(nonce, data, None)
    return PREFIX + base64.urlsafe_b64encode(nonce + sealed).decode("ascii")


def decrypt_text(value: str) -> str:
    """Decrypt a value written by encrypt_text. Legacy plaintext values pass through unchanged."""
    if not value.startswith(PREFIX):
        return value
    try:
        blob = base64.urlsafe_b64decode(value[len(PREFIX):].encode("ascii"))
        nonce, sealed = blob[:_NONCE_BYTES], blob[_NONCE_BYTES:]
        return AESGCM(_load_key()).decrypt(nonce, sealed, None).decode("utf-8")
    except (InvalidTag, ValueError, UnicodeDecodeError):
        logger.error("Could not decrypt an encrypted database value. Check DATA_ENCRYPTION_KEY.")
        return ""


class EncryptedText(TypeDecorator):
    """Text column encrypted at rest with AES-256-GCM. Reads old plaintext rows unchanged."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_text(str(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return decrypt_text(str(value))


class EncryptedJSON(TypeDecorator):
    """JSON column stored as AES-256-GCM encrypted text. Reads old plaintext JSON rows unchanged."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_text(json.dumps(value, ensure_ascii=False))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        raw = decrypt_text(str(value))
        if not raw:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None


def encrypt_plaintext_rows(db) -> int:
    """Encrypt values that were stored before field encryption was enabled. Returns the number of changed values."""
    from sqlalchemy import text
    from . import models

    targets = [
        (models.Diagnostic, ["problem_description", "symptoms", "answers", "summary", "result"]),
        (models.DiagnosticObservation, ["detail"]),
        (models.SavedDevice, ["nickname", "serial_note"]),
        (models.BugReport, ["title", "description", "admin_note"]),
        (models.Profile, ["full_name", "country"]),
    ]
    changed = 0
    for model, columns in targets:
        table = model.__tablename__
        pk = "user_id" if table == models.Profile.__tablename__ else "id"
        for col in columns:
            rows = db.execute(
                text(f"SELECT {pk}, {col} FROM {table} WHERE {col} IS NOT NULL AND {col} != '' AND {col} NOT LIKE :prefix"),
                {"prefix": PREFIX + "%"},
            ).all()
            if not rows:
                continue
            for row in rows:
                db.execute(text(f"UPDATE {table} SET {col} = :val WHERE {pk} = :pk"), {"val": encrypt_text(str(row[1])), "pk": row[0]})
                changed += 1
    if changed:
        db.commit()
        logger.info("Encrypted %s stored sensitive values.", changed)
    return changed
