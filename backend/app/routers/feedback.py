from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import BugReport, User
from ..schemas import BugReportCreate
from ..services.rate_limit import enforce_rate_limit
from ..services.audit import record_audit

router = APIRouter(prefix="/feedback", tags=["feedback"])


def serialize_report(report: BugReport) -> dict:
    return {
        "id": report.id, "kind": report.kind, "title": report.title, "description": report.description,
        "page": report.page, "status": report.status, "admin_note": report.admin_note or "",
        "created_at": report.created_at.isoformat() + "Z", "updated_at": report.updated_at.isoformat() + "Z",
        "resolved_at": report.resolved_at.isoformat() + "Z" if report.resolved_at else None,
    }


@router.post("/bug-reports", status_code=201)
def create_bug_report(
    payload: BugReportCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "feedback.bug_report", 10, 3600, user.id)
    report = BugReport(
        user_id=user.id, kind=payload.kind, title=payload.title.strip(),
        description=payload.description.strip(), page=payload.page.strip()[:200],
    )
    db.add(report)
    db.flush()
    record_audit(db, user.id, "bug_report.created", "bug_report", str(report.id), {"kind": report.kind, "page": report.page})
    db.commit()
    db.refresh(report)
    return serialize_report(report)


@router.get("/bug-reports")
def list_my_bug_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reports = db.scalars(
        select(BugReport).where(BugReport.user_id == user.id).order_by(BugReport.id.desc()).limit(100)
    ).all()
    return {"reports": [serialize_report(r) for r in reports]}
