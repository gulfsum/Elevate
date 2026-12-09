from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.knowledge_base.models import Article, Intervention
from app.modules.knowledge_base.service import TIER_RANK
from app.modules.subscriptions.entitlements import user_limits

router = APIRouter(prefix="/library", tags=["knowledge_base"])


def _iv(iv: Intervention) -> dict:
    return {"slug": iv.slug, "name": iv.name, "modality": iv.modality, "description": iv.description,
            "intended_use": iv.intended_use, "evidence_summary": iv.evidence_summary, "evidence_quality": iv.evidence_quality,
            "limitations": iv.limitations, "cautions": iv.cautions, "requires_professional": iv.requires_professional,
            "steps": iv.self_guided_steps,
            "sources": [{"citation": s.citation, "url": s.url, "verification_status": s.verification_status} for s in iv.sources]}


@router.get("/articles")
def list_articles(db: Session = Depends(get_db), user=Depends(get_current_user)):  # noqa: ANN001
    tier = user_limits(db, user.id)["library_tier"]
    return [{"slug": a.slug, "title": a.title, "summary": a.summary, "topic": a.topic, "tier": a.tier,
             "reading_minutes": a.reading_minutes, "locked": TIER_RANK[a.tier] > TIER_RANK[tier]}
            for a in db.query(Article).filter_by(status="approved").order_by(Article.tier, Article.title)]


@router.get("/articles/{slug}")
def get_article(slug: str, db: Session = Depends(get_db), user=Depends(get_current_user)):  # noqa: ANN001
    a = db.query(Article).filter_by(slug=slug, status="approved").first()
    if not a:
        raise HTTPException(404, "Article not found")
    tier = user_limits(db, user.id)["library_tier"]
    if TIER_RANK[a.tier] > TIER_RANK[tier]:
        raise HTTPException(402, "This article is part of a paid plan.")
    iv = db.query(Intervention).filter_by(slug=a.intervention_slug, status="approved").first() if a.intervention_slug else None
    return {"slug": a.slug, "title": a.title, "summary": a.summary, "body": a.body, "topic": a.topic,
            "reading_minutes": a.reading_minutes, "intervention": _iv(iv) if iv else None}


@router.get("/interventions")
def list_interventions(db: Session = Depends(get_db), user=Depends(get_current_user)):  # noqa: ANN001
    return [_iv(i) for i in db.query(Intervention).filter_by(status="approved").order_by(Intervention.name)]
