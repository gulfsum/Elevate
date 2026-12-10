"""My Inner Map. PRIVATE: never read by EUNOIA Twin, matching, recommendations for others, analytics or advertising."""
import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON, EncryptedText
from app.core.db import Base, TimestampMixin, new_id


class InnerMapEntry(Base, TimestampMixin):
    __tablename__ = "inner_map_entries"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    situation: Mapped[str | None] = mapped_column(EncryptedText)
    situation_tags: Mapped[list | None] = mapped_column(EncryptedJSON)
    thoughts: Mapped[str | None] = mapped_column(EncryptedText)
    emotions: Mapped[list | None] = mapped_column(EncryptedJSON)
    intensity: Mapped[int | None] = mapped_column(Integer)
    sensations: Mapped[str | None] = mapped_column(EncryptedText)
    behaviours: Mapped[str | None] = mapped_column(EncryptedText)
    coping: Mapped[str | None] = mapped_column(EncryptedText)
    helped_tags: Mapped[list | None] = mapped_column(EncryptedJSON)
    helpful_response: Mapped[str | None] = mapped_column(EncryptedText)


class InnerMapObservation(Base, TimestampMixin):
    """Something the person noticed about themselves, in their own words. Kept apart from EUNOIA's suggestions."""
    __tablename__ = "inner_map_observations"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(EncryptedText)
    source: Mapped[str] = mapped_column(String(16), default="user")   # always "user"
