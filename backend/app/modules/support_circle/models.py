import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON, EncryptedText
from app.core.db import Base, TimestampMixin, new_id, utcnow


class SupportContact(Base, TimestampMixin):
    """Someone the person chose to include in their Support Circle. EUNOIA never contacts them."""
    __tablename__ = "support_contacts"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(EncryptedText)
    relationship: Mapped[str] = mapped_column(String(16))   # friend | family | partner | therapist | counsellor | other
    phone: Mapped[str | None] = mapped_column(EncryptedText)
    email: Mapped[str | None] = mapped_column(EncryptedText)
    note: Mapped[str | None] = mapped_column(EncryptedText)
    share: Mapped[list] = mapped_column(JSON, default=list)  # what the person is happy to share: plan, how_im_doing
    in_plan: Mapped[bool] = mapped_column(Boolean, default=True)


class MaintenancePlan(Base):
    """'My plan for staying well'. One per person, entirely their own words."""
    __tablename__ = "maintenance_plans"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    data: Mapped[dict] = mapped_column(EncryptedJSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class WeeklyReflection(Base, TimestampMixin):
    __tablename__ = "weekly_reflections"
    __table_args__ = (UniqueConstraint("programme_id", "week"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    programme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user_programmes.id", ondelete="CASCADE"), index=True)
    week: Mapped[int] = mapped_column(Integer)
    pathway: Mapped[str] = mapped_column(String(48))
    answers: Mapped[dict | None] = mapped_column(EncryptedJSON)
    summary: Mapped[str | None] = mapped_column(EncryptedText)
    skipped: Mapped[bool] = mapped_column(Boolean, default=False)
