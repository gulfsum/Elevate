"""Twin tables. Only declared, non-sensitive social data lives here."""
import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedText
from app.core.db import Base, TimestampMixin, new_id


class TwinProfile(Base, TimestampMixin):
    __tablename__ = "twin_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    consented_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    birth_date: Mapped[str] = mapped_column(EncryptedText)            # ISO date, encrypted; only "is adult" and age are derived
    age_assurance: Mapped[str] = mapped_column(String(24), default="self_declared")
    nickname: Mapped[str] = mapped_column(EncryptedText)
    city: Mapped[str] = mapped_column(String(32), index=True)          # city key only, never coordinates
    extra_city: Mapped[str | None] = mapped_column(String(32))
    photo: Mapped[str | None] = mapped_column(EncryptedText)
    bio: Mapped[str | None] = mapped_column(EncryptedText)
    gender: Mapped[str] = mapped_column(String(16), default="undisclosed")  # woman|man|nonbinary|undisclosed|self_describe
    gender_custom: Mapped[str | None] = mapped_column(EncryptedText)
    discover: Mapped[list] = mapped_column(JSON)                       # ["everyone"] or subset of women|men|nonbinary
    interests: Mapped[dict] = mapped_column(JSON)                      # genres, artists, songs, movies, hobbies, activities, places, social, languages, general
    visibility: Mapped[dict] = mapped_column(JSON)                     # field -> bool (plus age, gender, city, photo)
    discoverable: Mapped[bool] = mapped_column(Boolean, default=True)  # False = paused
    allow_requests: Mapped[bool] = mapped_column(Boolean, default=True)
    notify: Mapped[bool] = mapped_column(Boolean, default=True)
    restricted: Mapped[bool] = mapped_column(Boolean, default=False)   # set by moderation
    rec_day: Mapped[date | None] = mapped_column(Date)
    rec_ids: Mapped[list | None] = mapped_column(JSON)


class TwinAction(Base, TimestampMixin):
    """Skip or save a recommended profile."""
    __tablename__ = "twin_actions"
    __table_args__ = (UniqueConstraint("user_id", "target_id"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    target_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = mapped_column(String(8))   # skip | save


class TwinConnectionRequest(Base, TimestampMixin):
    __tablename__ = "twin_connection_requests"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    from_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    to_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending|accepted|declined|withdrawn
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TwinConnection(Base, TimestampMixin):
    __tablename__ = "twin_connections"
    __table_args__ = (UniqueConstraint("user_a", "user_b"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_a: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)  # lower uuid
    user_b: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TwinMessage(Base, TimestampMixin):
    __tablename__ = "twin_messages"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    connection_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("twin_connections.id", ondelete="CASCADE"), index=True)
    sender_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    body: Mapped[str] = mapped_column(EncryptedText)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TwinBlock(Base, TimestampMixin):
    __tablename__ = "twin_blocks"
    __table_args__ = (UniqueConstraint("blocker_id", "blocked_id"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    blocker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    blocked_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class TwinReport(Base, TimestampMixin):
    __tablename__ = "twin_reports"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    reporter_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    reported_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    reason: Mapped[str] = mapped_column(String(24))
    details: Mapped[str | None] = mapped_column(EncryptedText)
    status: Mapped[str] = mapped_column(String(12), default="open")   # open|reviewed|actioned|dismissed
    message_count: Mapped[int] = mapped_column(Integer, default=0)
