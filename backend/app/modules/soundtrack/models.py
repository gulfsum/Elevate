"""Your Soundtrack: preferences, saved songs, daily playlists, feedback and provider connections.

Provider tokens are encrypted at rest, never returned by any endpoint, and never logged.
"""
import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON, EncryptedText
from app.core.db import Base, TimestampMixin, new_id


class MusicPreferences(Base, TimestampMixin):
    __tablename__ = "music_preferences"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    prefs: Mapped[dict] = mapped_column(EncryptedJSON)
    set_up: Mapped[bool] = mapped_column(Boolean, default=False)   # False = skipped setup


class SavedTrack(Base, TimestampMixin):
    __tablename__ = "saved_tracks"
    __table_args__ = (UniqueConstraint("user_id", "track_key"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    track_key: Mapped[str] = mapped_column(String(64))


class DailyPlaylist(Base, TimestampMixin):
    __tablename__ = "daily_playlists"
    __table_args__ = (UniqueConstraint("user_id", "day"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date)
    track_keys: Mapped[list] = mapped_column(JSON)
    meta: Mapped[dict] = mapped_column(JSON)           # line, title, description, mood
    provider_playlist_url: Mapped[str | None] = mapped_column(String(300))


class MusicRecommendation(Base, TimestampMixin):
    """What happened to a recommendation: replaced (skipped), opened, saved, unsaved."""
    __tablename__ = "music_recommendations"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    track_key: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(16))


class MusicConnection(Base, TimestampMixin):
    __tablename__ = "music_connections"
    __table_args__ = (UniqueConstraint("user_id", "provider"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(24))
    access_token: Mapped[str] = mapped_column(EncryptedText)
    refresh_token: Mapped[str | None] = mapped_column(EncryptedText)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scope: Mapped[str | None] = mapped_column(String(300))
    display_name: Mapped[str | None] = mapped_column(EncryptedText)


class MusicOAuthState(Base, TimestampMixin):
    """Short-lived PKCE state for an in-progress connection."""
    __tablename__ = "music_oauth_states"
    state: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(24))
    code_verifier: Mapped[str] = mapped_column(EncryptedText)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
