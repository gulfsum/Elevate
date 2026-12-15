import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, new_id


class Thought(Base, TimestampMixin):
    """A Daily Thought. attribution is 'original' (written for EUNOIA) or 'attributed' (a real, verified quotation)."""
    __tablename__ = "thoughts"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    text: Mapped[str] = mapped_column(Text, unique=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    tone: Mapped[str] = mapped_column(String(24))
    attribution: Mapped[str] = mapped_column(String(16), default="original")
    author: Mapped[str | None] = mapped_column(String(120))
    source: Mapped[str | None] = mapped_column(String(300))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)  # attributed quotes must be verified before use
    language: Mapped[str] = mapped_column(String(8), default="en")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class DailyThoughtShown(Base, TimestampMixin):
    __tablename__ = "daily_thoughts_shown"
    __table_args__ = (UniqueConstraint("user_id", "shown_on"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    thought_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("thoughts.id", ondelete="CASCADE"))
    shown_on: Mapped[date] = mapped_column(Date)


class ThoughtFavourite(Base, TimestampMixin):
    __tablename__ = "thought_favourites"
    __table_args__ = (UniqueConstraint("user_id", "thought_id"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    thought_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("thoughts.id", ondelete="CASCADE"))
