import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON
from app.core.db import Base, TimestampMixin, new_id, utcnow


class InstrumentStatus(Base):
    """Clinical governance switch per instrument/module. Clinical admins can disable instantly."""
    __tablename__ = "instrument_status"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    review_status: Mapped[str] = mapped_column(String(24), default="pending_review")  # pending_review|approved|disabled
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column()
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AssessmentSession(Base, TimestampMixin):
    __tablename__ = "assessment_sessions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    instrument_key: Mapped[str] = mapped_column(String(64), index=True)
    instrument_version: Mapped[str] = mapped_column(String(16))
    kind: Mapped[str] = mapped_column(String(16))  # validated | reflective
    status: Mapped[str] = mapped_column(String(16), default="in_progress")  # in_progress | paused_for_safety | completed | abandoned
    answers: Mapped[dict] = mapped_column(EncryptedJSON, default=dict)  # item_key -> value | None(skipped)
    position: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AssessmentResult(Base, TimestampMixin):
    __tablename__ = "assessment_results"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assessment_sessions.id", ondelete="CASCADE"), unique=True)
    instrument_key: Mapped[str] = mapped_column(String(64), index=True)
    total: Mapped[int | None] = mapped_column(Integer)  # plain int for longitudinal charts
    band: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[dict] = mapped_column(EncryptedJSON)  # full result incl. subscales/themes
