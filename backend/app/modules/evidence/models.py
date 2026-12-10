import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow

CONTENT_STATUSES = ("draft", "pending_clinical_review", "approved", "withdrawn")


class ContentItem(Base):
    """Governance record for one piece of therapeutic content (pathway, session, technique, flow, audio script).

    The text lives in code; this row says which version a clinician reviewed and whether it may be shown as approved.
    A new content version resets an approval to pending_clinical_review.
    """
    __tablename__ = "content_items"
    content_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(24))          # pathway | session | technique | moment_flow | audio
    programme: Mapped[str | None] = mapped_column(String(48), index=True)
    title: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(16))
    references: Mapped[list] = mapped_column(JSON, default=list)
    language: Mapped[str] = mapped_column(String(8), default="en")
    audience: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(24), default="pending_clinical_review", index=True)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column()
    reviewer_name: Mapped[str | None] = mapped_column(String(128))
    reviewed_version: Mapped[str | None] = mapped_column(String(16))
    review_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
