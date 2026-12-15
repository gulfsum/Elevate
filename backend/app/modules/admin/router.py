"""Administration and clinical governance.

Privacy by design: no endpoint here returns journal entries, conversation content, mood notes,
assessment answers or reflections. Admins see accounts, aggregates and content, never private writing.
"""
import uuid
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.db import get_db, utcnow
from app.core.deps import require_admin, require_clinical, require_clinical_reviewer
from app.core.ratelimit import client_ip
from app.modules.ai_companion.models import Message
from app.modules.assessments.instruments import INSTRUMENTS
from app.modules.assessments.models import AssessmentResult, InstrumentStatus
from app.modules.assessments.reflective import REFLECTIVE
from app.modules.knowledge_base.models import Article, EvidenceSource, Intervention
from app.modules.programmes.content import FOCUSES
from app.modules.programmes.models import ProgrammeTemplateStatus, UserProgramme
from app.modules.safety.models import SafetyEvent
from app.modules.subscriptions.entitlements import effective_plan
from app.modules.subscriptions.models import Subscription, UsageCounter
from app.modules.users.models import ROLES, AuditLog, User, audit

router = APIRouter(prefix="/admin", tags=["admin"])


# Users ---------------------------------------------------------------------

@router.get("/users")
def users(q: str | None = None, page: int = 1, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    query = db.query(User)
    if q:
        query = query.filter(User.email.ilike(f"%{q.lower()}%"))
    total = query.count()
    rows = query.order_by(User.created_at.desc()).offset((max(page, 1) - 1) * 50).limit(50).all()
    subs = {s.user_id: s for s in db.query(Subscription).filter(Subscription.user_id.in_([u.id for u in rows]))}
    return {"total": total, "page": page, "users": [
        {"id": str(u.id), "email": u.email, "role": u.role, "is_active": u.is_active, "created_at": u.created_at.isoformat(),
         "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
         "plan": effective_plan(subs.get(u.id)), "subscription_status": subs[u.id].status if u.id in subs else None}
        for u in rows]}


class UserUpdate(BaseModel):
    role: Literal["user", "clinical_admin", "admin"] | None = None
    is_active: bool | None = None


@router.patch("/users/{user_id}")
def update_user(user_id: uuid.UUID, body: UserUpdate, request: Request, db: Session = Depends(get_db),
                admin: User = Depends(require_admin)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")
    if u.id == admin.id and (body.role not in (None, "admin") or body.is_active is False):
        raise HTTPException(409, "You can't remove your own admin access.")
    changes = body.model_dump(exclude_none=True)
    for k, v in changes.items():
        setattr(u, k, v)
    audit(db, "admin.user_updated", actor_id=admin.id, target=str(u.id), ip=client_ip(request), **changes)
    db.commit()
    return {"ok": True}


# Metrics -------------------------------------------------------------------

@router.get("/metrics/system")
def system_metrics(db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    now = utcnow()
    period = now.strftime("%Y-%m")
    usage = db.query(func.coalesce(func.sum(UsageCounter.companion_messages), 0), func.coalesce(func.sum(UsageCounter.input_tokens), 0),
                     func.coalesce(func.sum(UsageCounter.output_tokens), 0)).filter(UsageCounter.period == period).one()
    from app.core.config import get_settings

    s = get_settings()
    subs = db.query(Subscription).all()
    plan_counts: dict[str, int] = {"free": 0, "premium": 0, "elite": 0}
    for sub in subs:
        plan_counts[effective_plan(sub)] += 1
    total_users = db.query(User).count()
    plan_counts["free"] += total_users - len(subs)
    return {
        "users_total": total_users,
        "users_active_7d": db.query(User).filter(User.last_login_at >= now - timedelta(days=7)).count(),
        "plans": plan_counts,
        "assessments_completed_30d": db.query(AssessmentResult).filter(AssessmentResult.created_at >= now - timedelta(days=30)).count(),
        "active_programmes": db.query(UserProgramme).filter_by(status="active").count(),
        "companion_this_month": {"messages": int(usage[0]), "input_tokens": int(usage[1]), "output_tokens": int(usage[2]),
                                 "estimated_cost_usd": round(usage[1] / 1e6 * s.llm_input_cost_per_mtok + usage[2] / 1e6 * s.llm_output_cost_per_mtok, 2)},
    }


@router.get("/metrics/safety")
def safety_metrics(days: int = 30, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    since = utcnow() - timedelta(days=max(1, min(days, 365)))
    rows = db.query(SafetyEvent.level, SafetyEvent.source, func.count()).filter(SafetyEvent.created_at >= since) \
        .group_by(SafetyEvent.level, SafetyEvent.source).all()
    cats: dict[str, int] = {}
    for (c,) in db.query(SafetyEvent.categories).filter(SafetyEvent.created_at >= since):
        for cat in c or []:
            cats[cat] = cats.get(cat, 0) + 1
    return {"days": days, "by_level_and_source": [{"level": l, "source": s, "count": n} for l, s, n in rows],
            "by_category": cats,
            "note": "Aggregates only. The safety system stores no user text. Review detection rules regularly with clinicians."}


@router.get("/metrics/ai-quality")
def ai_quality(days: int = 30, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    since = utcnow() - timedelta(days=max(1, min(days, 365)))
    q = db.query(Message).filter(Message.role == "assistant", Message.created_at >= since)
    total = q.count()
    helpful = q.filter(Message.feedback == 1).count()
    unhelpful = q.filter(Message.feedback == -1).count()
    flagged: dict[str, int] = {}
    for (flags,) in db.query(Message.guard_flags).filter(Message.role == "assistant", Message.created_at >= since):
        for f in flags or []:
            flagged[f] = flagged.get(f, 0) + 1
    crisis = db.query(Message).filter(Message.role == "safety", Message.created_at >= since).count()
    with_refs = q.filter(func.json_array_length(Message.references) > 0).count()
    return {"assistant_replies": total, "feedback_helpful": helpful, "feedback_not_helpful": unhelpful,
            "output_guard_interventions": flagged, "deterministic_crisis_responses": crisis,
            "replies_grounded_in_library": with_refs}


# Clinical governance: instruments & programmes ------------------------------

@router.get("/governance/instruments")
def instruments(db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    from app.modules.assessments.router import is_enabled

    out = []
    for key, d in list(INSTRUMENTS.items()) + list(REFLECTIVE.items()):
        row = db.get(InstrumentStatus, key)
        out.append({"key": key, "name": d.name, "validated": key in INSTRUMENTS, "enabled": is_enabled(db, key),
                    "licence_status": d.licence_status if key in INSTRUMENTS else "original_content",
                    "licence": d.licence if key in INSTRUMENTS else "Original Elevate content (not validated)",
                    "review_status": row.review_status if row else "pending_review", "notes": row.notes if row else None,
                    "reviewed_at": row.reviewed_at.isoformat() if row and row.reviewed_at else None})
    return out


class GovernanceIn(BaseModel):
    enabled: bool
    notes: str | None = Field(None, max_length=2000)
    approve: bool = False


@router.post("/governance/instruments/{key}")
def set_instrument(key: str, body: GovernanceIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    if key not in INSTRUMENTS and key not in REFLECTIVE:
        raise HTTPException(404, "Unknown instrument")
    if body.enabled or body.approve:
        # Enabling or approving is a clinical decision; disabling is allowed for any admin (safety first).
        if admin.role != "clinical_admin":
            raise HTTPException(403, "Only clinical administrators can enable or approve instruments.")
        inst = INSTRUMENTS.get(key)
        if body.enabled and inst and inst.licence_status != "cleared" and not body.notes:
            raise HTTPException(409, "This instrument needs licence permission. Record the permission reference in notes.")
    row = db.get(InstrumentStatus, key) or InstrumentStatus(key=key)
    row.enabled = body.enabled
    row.notes = body.notes
    if body.approve:
        row.review_status, row.reviewed_by, row.reviewed_at = "approved", admin.id, utcnow()
    elif not body.enabled:
        row.review_status = "disabled"
    db.add(row)
    audit(db, "governance.instrument", actor_id=admin.id, target=key, ip=client_ip(request), enabled=body.enabled, approve=body.approve)
    db.commit()
    return {"ok": True}


@router.get("/governance/programmes")
def programmes(db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    out = []
    for key, f in FOCUSES.items():
        row = db.get(ProgrammeTemplateStatus, key)
        out.append({"focus": key, "name": f.name, "enabled": row.enabled if row else True,
                    "review_status": row.review_status if row else "pending_review", "notes": row.notes if row else None})
    return out


@router.post("/governance/programmes/{focus}")
def set_programme(focus: str, body: GovernanceIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    if focus not in FOCUSES:
        raise HTTPException(404, "Unknown programme")
    if (body.enabled or body.approve) and admin.role != "clinical_admin":
        raise HTTPException(403, "Only clinical administrators can enable or approve programmes.")
    row = db.get(ProgrammeTemplateStatus, focus) or ProgrammeTemplateStatus(focus=focus)
    row.enabled, row.notes = body.enabled, body.notes
    if body.approve:
        row.review_status, row.reviewed_by, row.reviewed_at = "approved", admin.id, utcnow()
    elif not body.enabled:
        row.review_status = "disabled"
    db.add(row)
    audit(db, "governance.programme", actor_id=admin.id, target=focus, ip=client_ip(request), enabled=body.enabled)
    db.commit()
    return {"ok": True}


# Clinical governance: evidence library -------------------------------------

def _iv_admin(iv: Intervention) -> dict:
    return {"id": str(iv.id), "slug": iv.slug, "name": iv.name, "modality": iv.modality, "status": iv.status,
            "description": iv.description, "intended_use": iv.intended_use, "evidence_summary": iv.evidence_summary,
            "evidence_quality": iv.evidence_quality, "limitations": iv.limitations, "cautions": iv.cautions,
            "requires_professional": iv.requires_professional, "steps": iv.self_guided_steps,
            "authored_by": iv.authored_by, "review_notes": iv.review_notes,
            "reviewed_at": iv.reviewed_at.isoformat() if iv.reviewed_at else None,
            "sources": [{"id": str(s.id), "citation": s.citation, "verification_status": s.verification_status} for s in iv.sources]}


@router.get("/library/interventions")
def admin_interventions(db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    return [_iv_admin(i) for i in db.query(Intervention).order_by(Intervention.name)]


class InterventionIn(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9-]{3,64}$")
    name: str
    modality: str
    description: str
    intended_use: str
    evidence_summary: str
    evidence_quality: Literal["high", "moderate", "low", "emerging", "expert_consensus"]
    limitations: str
    cautions: str
    requires_professional: bool = False
    steps: list[str] = Field(default_factory=list)
    source_ids: list[uuid.UUID] = Field(default_factory=list)


@router.post("/library/interventions", status_code=201)
def create_intervention(body: InterventionIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    if db.query(Intervention).filter_by(slug=body.slug).first():
        raise HTTPException(409, "Slug already exists")
    data = body.model_dump(exclude={"steps", "source_ids"})
    iv = Intervention(**data, self_guided_steps=body.steps, status="draft", authored_by=str(admin.id))
    iv.sources = db.query(EvidenceSource).filter(EvidenceSource.id.in_(body.source_ids)).all() if body.source_ids else []
    db.add(iv)
    audit(db, "library.intervention_created", actor_id=admin.id, target=body.slug, ip=client_ip(request))
    db.commit()
    return _iv_admin(iv)


class ReviewIn(BaseModel):
    action: Literal["submit", "approve", "reject", "retire"]
    notes: str | None = Field(None, max_length=2000)


def _apply_review(obj, body: ReviewIn, admin: User) -> None:  # noqa: ANN001
    if body.action == "submit":
        if obj.status not in ("draft",):
            raise HTTPException(409, "Only drafts can be submitted for review.")
        obj.status = "in_review"
    elif body.action == "approve":
        if admin.role != "clinical_admin":
            raise HTTPException(403, "Only clinical administrators can approve clinical content.")
        if obj.status != "in_review":
            raise HTTPException(409, "Content must be in review before approval.")
        if obj.authored_by == str(admin.id):
            raise HTTPException(409, "Two-person rule: content must be approved by someone other than its author.")
        obj.status, obj.reviewed_by, obj.reviewed_at = "approved", admin.id, utcnow()
    elif body.action == "reject":
        if admin.role != "clinical_admin":
            raise HTTPException(403, "Only clinical administrators can reject clinical content.")
        obj.status = "draft"
    elif body.action == "retire":
        obj.status = "retired"  # immediate removal from users and from AI retrieval; any admin can do this
    if hasattr(obj, "review_notes") and body.notes:
        obj.review_notes = body.notes


@router.post("/library/interventions/{slug}/review")
def review_intervention(slug: str, body: ReviewIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    iv = db.query(Intervention).filter_by(slug=slug).first()
    if not iv:
        raise HTTPException(404, "Not found")
    if body.action == "approve" and any(s.verification_status == "rejected" for s in iv.sources):
        raise HTTPException(409, "A linked source was rejected during verification.")
    _apply_review(iv, body, admin)
    audit(db, "library.intervention_review", actor_id=admin.id, target=slug, ip=client_ip(request), action=body.action)
    db.commit()
    return _iv_admin(iv)


@router.get("/library/articles")
def admin_articles(db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    return [{"id": str(a.id), "slug": a.slug, "title": a.title, "topic": a.topic, "tier": a.tier, "status": a.status,
             "summary": a.summary, "body": a.body, "authored_by": a.authored_by,
             "reviewed_at": a.reviewed_at.isoformat() if a.reviewed_at else None} for a in db.query(Article).order_by(Article.title)]


class ArticleIn(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9-]{3,96}$")
    title: str
    summary: str
    body: str
    topic: str
    tier: Literal["free", "premium", "elite"] = "free"
    reading_minutes: int = 4
    intervention_slug: str | None = None


@router.post("/library/articles", status_code=201)
def create_article(body: ArticleIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    if db.query(Article).filter_by(slug=body.slug).first():
        raise HTTPException(409, "Slug already exists")
    a = Article(**body.model_dump(), status="draft", authored_by=str(admin.id))
    db.add(a)
    audit(db, "library.article_created", actor_id=admin.id, target=body.slug, ip=client_ip(request))
    db.commit()
    return {"id": str(a.id), "slug": a.slug, "status": a.status}


@router.post("/library/articles/{slug}/review")
def review_article(slug: str, body: ReviewIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    a = db.query(Article).filter_by(slug=slug).first()
    if not a:
        raise HTTPException(404, "Not found")
    _apply_review(a, body, admin)
    audit(db, "library.article_review", actor_id=admin.id, target=slug, ip=client_ip(request), action=body.action)
    db.commit()
    return {"slug": a.slug, "status": a.status}


@router.get("/library/sources")
def sources(db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    return [{"id": str(s.id), "citation": s.citation, "organisation": s.organisation, "source_type": s.source_type, "year": s.year,
             "url": s.url, "verification_status": s.verification_status, "verification_notes": s.verification_notes,
             "verified_at": s.verified_at.isoformat() if s.verified_at else None}
            for s in db.query(EvidenceSource).order_by(EvidenceSource.year.desc().nullslast())]


class SourceIn(BaseModel):
    citation: str
    organisation: str | None = None
    source_type: str
    year: int | None = None
    url: str | None = None


@router.post("/library/sources", status_code=201)
def create_source(body: SourceIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    s = EvidenceSource(**body.model_dump())
    db.add(s)
    audit(db, "library.source_created", actor_id=admin.id, ip=client_ip(request))
    db.commit()
    return {"id": str(s.id)}


class VerifyIn(BaseModel):
    status: Literal["verified", "rejected"]
    notes: str = Field(min_length=3, max_length=2000, description="What was checked (e.g. opened DOI, claim on p.4)")


@router.post("/library/sources/{source_id}/verify")
def verify_source(source_id: uuid.UUID, body: VerifyIn, request: Request, db: Session = Depends(get_db),
                  admin: User = Depends(require_clinical_reviewer)):
    s = db.get(EvidenceSource, source_id)
    if not s:
        raise HTTPException(404, "Not found")
    s.verification_status, s.verification_notes, s.verified_by, s.verified_at = body.status, body.notes, admin.id, utcnow()
    audit(db, "library.source_verified", actor_id=admin.id, target=str(s.id), ip=client_ip(request), status=body.status)
    db.commit()
    return {"ok": True}


@router.get("/audit-log")
def audit_log(page: int = 1, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset((max(page, 1) - 1) * 100).limit(100)
    return [{"id": str(r.id), "actor_id": str(r.actor_id) if r.actor_id else None, "action": r.action, "target": r.target,
             "detail": r.detail, "created_at": r.created_at.isoformat()} for r in rows]
