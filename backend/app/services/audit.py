from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import AuditLog


def record_audit(db: Session, user_id: str | None, action: str, entity: str = "", entity_id: str = "", detail: dict | None = None, ip: str = "") -> None:
    db.add(AuditLog(user_id=user_id, action=action, entity=entity, entity_id=str(entity_id or ""), detail=detail or {}, ip_address=ip or ""))
