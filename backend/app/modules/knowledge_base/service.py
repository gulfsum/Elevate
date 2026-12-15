"""Retrieval over APPROVED, reviewed content only (RAG). Uses Postgres full-text search.

Upgrade path: add pgvector embeddings for semantic retrieval; keep the approval filter.
"""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import utcnow
from app.modules.knowledge_base import seed_data
from app.modules.knowledge_base.models import Article, EvidenceSource, Intervention

TIER_RANK = {"free": 0, "premium": 1, "elite": 2}


def retrieve(db: Session, query: str, limit: int = 4) -> list[dict]:
    if not query.strip():
        return []
    tsq = func.plainto_tsquery("english", query)
    # OR the query terms so short conversational messages still retrieve something relevant.
    words = [w for w in "".join(c if c.isalnum() else " " for c in query.lower()).split() if len(w) > 3][:12]
    or_q = func.to_tsquery("english", " | ".join(words)) if words else tsq
    i_doc = func.to_tsvector("english", Intervention.name + " " + Intervention.description + " " + Intervention.intended_use)
    a_doc = func.to_tsvector("english", Article.title + " " + Article.summary + " " + Article.body)
    out: list[dict] = []
    rows = db.execute(
        select(Intervention, func.ts_rank(i_doc, or_q).label("rank"))
        .where(Intervention.status == "approved", i_doc.op("@@")(or_q)).order_by(func.ts_rank(i_doc, or_q).desc()).limit(limit)
    ).all()
    for iv, rank in rows:
        out.append({"type": "intervention", "slug": iv.slug, "title": iv.name, "rank": float(rank),
                    "text": f"{iv.description} Intended use: {iv.intended_use} Evidence: {iv.evidence_summary} "
                            f"Limitations: {iv.limitations} Cautions: {iv.cautions}"
                            + (" PROFESSIONAL ONLY: describe, never guide this treatment." if iv.requires_professional else ""),
                    "steps": iv.self_guided_steps, "requires_professional": iv.requires_professional,
                    "sources": [s.citation for s in iv.sources]})
    rows = db.execute(
        select(Article, func.ts_rank(a_doc, or_q).label("rank"))
        .where(Article.status == "approved", a_doc.op("@@")(or_q)).order_by(func.ts_rank(a_doc, or_q).desc()).limit(2)
    ).all()
    for a, rank in rows:
        out.append({"type": "article", "slug": a.slug, "title": a.title, "rank": float(rank), "text": a.body[:1200],
                    "requires_professional": False, "sources": []})
    out.sort(key=lambda r: r["rank"], reverse=True)
    return out[:limit]


def seed(db: Session, approve_for_dev: bool | None = None) -> dict:
    """Idempotent. In development, content is auto-approved (clearly noted) so the app is usable;
    elsewhere it lands as 'in_review' awaiting clinical sign-off."""
    if approve_for_dev is None:
        approve_for_dev = not get_settings().is_production
    status = "approved" if approve_for_dev else "in_review"
    note = "Auto-approved for DEVELOPMENT only. Requires clinical review before launch." if approve_for_dev else None
    sources = {}
    for key, data in seed_data.SOURCES.items():
        src = db.query(EvidenceSource).filter_by(citation=data["citation"]).first()
        if not src:
            src = EvidenceSource(**data)
            db.add(src)
        sources[key] = src
    db.flush()
    created = 0
    for data in seed_data.INTERVENTIONS:
        if db.query(Intervention).filter_by(slug=data["slug"]).first():
            continue
        d = dict(data)
        src_keys = d.pop("sources")
        steps = d.pop("steps")
        iv = Intervention(**d, self_guided_steps=steps, status=status, authored_by="seed", review_notes=note,
                          reviewed_at=utcnow() if approve_for_dev else None)
        iv.sources = [sources[k] for k in src_keys]
        db.add(iv)
        created += 1
    for data in seed_data.ARTICLES:
        if db.query(Article).filter_by(slug=data["slug"]).first():
            continue
        db.add(Article(**data, status=status, authored_by="seed", reviewed_at=utcnow() if approve_for_dev else None))
        created += 1
    db.commit()
    return {"created": created, "status": status}
