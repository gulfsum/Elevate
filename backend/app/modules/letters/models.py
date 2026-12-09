"""A Letter to Myself: monthly letters, the person's permissions, and per-entry exclusions."""
import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON
from app.core.db import Base, TimestampMixin, new_id


class MonthlyLetterPermission(Base, TimestampMixin):
    __tablename__ = "monthly_letter_permissions"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    sources: Mapped[dict] = mapped_column(JSON)          # {"journal": bool, "mood": bool, ...}
    style: Mapped[str] = mapped_column(String(16), default="gentle")
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dismissed_month: Mapped[str | None] = mapped_column(String(7))


class MonthlyReflectionSource(Base, TimestampMixin):
    """An individual entry the person chose to leave out of their letters."""
    __tablename__ = "monthly_reflection_sources"
    __table_args__ = (UniqueConstraint("user_id", "source_type", "source_id"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    source_type: Mapped[str] = mapped_column(String(16))
    source_id: Mapped[str] = mapped_column(String(64))
    excluded: Mapped[bool] = mapped_column(Boolean, default=True)


class MonthlyLetter(Base, TimestampMixin):
    __tablename__ = "monthly_letters"
    __table_args__ = (UniqueConstraint("user_id", "month"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    month: Mapped[str] = mapped_column(String(7))         # YYYY-MM
    style: Mapped[str] = mapped_column(String(16))
    content: Mapped[dict] = mapped_column(EncryptedJSON)   # sections, intentions
    sources_used: Mapped[dict] = mapped_column(JSON)       # counts per source only, no text
    edited: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
