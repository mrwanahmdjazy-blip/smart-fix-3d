from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import KnowledgeArticle, User
from ..services.sanitize import safe_http_url

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def serialize_article(a: KnowledgeArticle, with_body: bool = False) -> dict:
    data = {
        "id": a.id, "slug": a.slug, "category": a.category, "title_en": a.title_en, "title_ar": a.title_ar,
        "summary_en": a.summary_en, "summary_ar": a.summary_ar, "tags": a.tags or [],
        "updated_at": a.updated_at.isoformat() + "Z",
        "references": [
            {"title": r.title, "publisher": r.publisher, "url": safe_http_url(r.url), "accessed_at": r.accessed_at}
            for r in a.references
        ],
    }
    if with_body:
        data["body_en"] = a.body_en
        data["body_ar"] = a.body_ar
    return data


@router.get("")
def list_articles(
    q: str = Query(default="", max_length=120),
    category: str = Query(default="", max_length=40),
    limit: int = Query(default=24, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    articles = db.scalars(select(KnowledgeArticle).where(KnowledgeArticle.published.is_(True)).order_by(KnowledgeArticle.id)).all()
    term = q.strip().lower()
    filtered = []
    for a in articles:
        if category and category != "all" and a.category != category:
            continue
        hay = " ".join([a.title_en, a.title_ar, a.summary_en, a.summary_ar, a.body_en, a.body_ar, " ".join(a.tags or [])]).lower()
        if term and term not in hay:
            continue
        filtered.append(a)
    page = filtered[offset: offset + limit]
    return {"articles": [serialize_article(a) for a in page], "total": len(filtered), "limit": limit, "offset": offset}


@router.get("/{slug}")
def get_article(slug: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    article = db.scalar(select(KnowledgeArticle).where(KnowledgeArticle.slug == slug, KnowledgeArticle.published.is_(True)))
    if not article:
        raise HTTPException(status_code=404, detail={"code": "ARTICLE_NOT_FOUND", "message": "Knowledge article not found."})
    return serialize_article(article, with_body=True)
