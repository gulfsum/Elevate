from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db, utcnow
from app.core.deps import get_current_user, require_clinical
from app.core.ratelimit import client_ip
from app.modules.evidence import service
from app.modules.evidence.models import ContentItem
from app.modules.evidence.registry import TECHNIQUES, technique_view
from app.modules.programmes.pathways import PATHWAYS, overview
from app.modules.users.models import User, audit

router = APIRouter(prefix="/evidence", tags=["evidence"])
admin_router = APIRouter(prefix="/admin/content", tags=["admin"])


@router.get("/techniques")
def techniques(user: User = Depends(get_current_user)):
    return [technique_view(t) for t in TECHNIQUES]


@router.get("/techniques/{tid}")
def technique(tid: str, user: User = Depends(get_current_user)):
    if tid not in TECHNIQUES:
        raise HTTPException(404, "Technique not found")
    return technique_view(tid)


@router.get("/pathways/{key}")
def pathway(key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if key not in PATHWAYS:
        raise HTTPException(404, "Pathway not found")
    st = service.statuses(db)
    out = overview(key, lambda cid: service.status_of(db, cid, st))
    out["available"], out["unavailable_reason"] = service.pathway_available(db, key)
    return out


def _row(r: ContentItem) -> dict:
    return {"content_id": r.content_id, "kind": r.kind, "programme": r.programme, "title": r.title, "version": r.version,
            "references": r.references, "language": r.language, "audience": r.audience, "status": r.status,
            "reviewer": r.reviewer_name, "reviewed_version": r.reviewed_version,
            "review_date": r.review_date.isoformat() if r.review_date else None, "notes": r.notes}


@admin_router.get("")
def list_content(kind: str | None = None, db: Session = Depends(get_db), admin: User = Depends(require_clinical)):
    service.sync(db)
    db.commit()
    q = db.query(ContentItem)
    if kind:
        q = q.filter(ContentItem.kind == kind)
    return [_row(r) for r in q.order_by(ContentItem.content_id)]


class ReviewIn(BaseModel):
    action: str = Field(pattern="^(approve|withdraw|request_changes|restore)$")
    notes: str | None = Field(None, max_length=4000)


@admin_router.post("/{content_id}/review")
def review(content_id: str, body: ReviewIn, request: Request, db: Session = Depends(get_db),
           admin: User = Depends(require_clinical)):
    service.sync(db)
    row = db.get(ContentItem, content_id)
    if not row:
        raise HTTPException(404, "Unknown content")
    if body.action == "approve" and admin.role != "clinical_admin":
        raise HTTPException(403, "Only clinical administrators can approve therapeutic content.")
    if body.action == "approve":
        row.status, row.reviewed_version = "approved", row.version
        row.reviewer_id, row.reviewer_name, row.review_date = admin.id, admin.email, utcnow()
    elif body.action == "withdraw":
        row.status = "withdrawn"   # any admin may withdraw: stopping unsafe content must never wait for a reviewer
    elif body.action in ("request_changes", "restore"):
        row.status = "pending_clinical_review"
    row.notes = body.notes
    audit(db, f"content.{body.action}", actor_id=admin.id, target=content_id, ip=client_ip(request), version=row.version)
    db.commit()
    return _row(row)
