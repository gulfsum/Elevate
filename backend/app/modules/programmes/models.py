import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON, EncryptedText
from app.core.db import Base, TimestampMixin, new_id, utcnow


class ProgrammeTemplateStatus(Base):
    """Clinical governance switch per focus area."""
    __tablename__ = "programme_template_status"
    focus: Mapped[str] = mapped_column(String(48), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    review_status: Mapped[str] = mapped_column(String(24), default="pending_review")
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column()
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)


class UserProgramme(Base, TimestampMixin):
    __tablename__ = "user_programmes"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    focus: Mapped[str] = mapped_column(String(48))
    length_weeks: Mapped[int] = mapped_column(Integer)
    intensity: Mapped[str] = mapped_column(String(16))
    plan: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active | paused | completed | stopped
    start_date: Mapped[date] = mapped_column(Date)
    personal_goals: Mapped[str | None] = mapped_column(EncryptedText)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Pathway preferences: session_length (standard|short), pace (steady|gentle), slow_down, reduce_body_focus,
    # outcomes_opt_in. Chosen by the person; used only to adapt their own programme.
    preferences: Mapped[dict | None] = mapped_column(JSON)

    def current_week(self, today: date | None = None) -> int:
        today = today or date.today()
        days_per_week = 14 if (self.preferences or {}).get("pace") == "gentle" else 7
        return max(1, min(self.length_weeks, (today - self.start_date).days // days_per_week + 1))


class ActivityCompletion(Base):
    __tablename__ = "activity_completions"
    __table_args__ = (UniqueConstraint("programme_id", "week", "day", "activity_index"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    programme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user_programmes.id", ondelete="CASCADE"), index=True)
    week: Mapped[int] = mapped_column(Integer)
    day: Mapped[int] = mapped_column(Integer)
    activity_index: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(16))
    reflection: Mapped[str | None] = mapped_column(EncryptedText)
    mood_before: Mapped[int | None] = mapped_column(Integer)
    mood_after: Mapped[int | None] = mapped_column(Integer)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Goal(Base, TimestampMixin):
    __tablename__ = "goals"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(EncryptedText)
    target_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active | done | dropped
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProgrammeSessionProgress(Base):
    """Where someone is inside a session (one programme day), so they can pause and resume without losing work."""
    __tablename__ = "programme_session_progress"
    __table_args__ = (UniqueConstraint("programme_id", "week", "day"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    programme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user_programmes.id", ondelete="CASCADE"), index=True)
    week: Mapped[int] = mapped_column(Integer)
    day: Mapped[int] = mapped_column(Integer)
    step: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[dict | None] = mapped_column(EncryptedJSON)
    status: Mapped[str] = mapped_column(String(16), default="in_progress")  # in_progress | completed
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
