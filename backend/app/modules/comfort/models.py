"""My Comfort List. Everything the person writes is encrypted at rest; nothing is pre-filled for them."""
import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedText
from app.core.db import Base, TimestampMixin, new_id


class ComfortCategory(Base, TimestampMixin):
    """A custom category the person created (the six built-in ones live in code)."""
    __tablename__ = "comfort_categories"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(EncryptedText)


class ComfortItem(Base, TimestampMixin):
    __tablename__ = "comfort_items"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(48))      # built-in key, or "custom:<uuid>"
    title: Mapped[str] = mapped_column(EncryptedText)
    description: Mapped[str | None] = mapped_column(EncryptedText)
    notes: Mapped[str | None] = mapped_column(EncryptedText)
    photo: Mapped[str | None] = mapped_column(EncryptedText)  # optional small image as a data URI
    favourite: Mapped[bool] = mapped_column(Boolean, default=False)
    # Privacy: private items never appear in suggestions, on Today, in letters or in the companion's context.
    private: Mapped[bool] = mapped_column(Boolean, default=False)
    # Places only: the person says it's easy and safe for them to get to. Places are only suggested when True.
    easy_to_reach: Mapped[bool] = mapped_column(Boolean, default=False)
    last_suggested_on: Mapped[date | None] = mapped_column(Date)


class ComfortRevisit(Base, TimestampMixin):
    """The person told us they revisited something from their list (tapped "I did this")."""
    __tablename__ = "comfort_revisits"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("comfort_items.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(48))
    on: Mapped[date] = mapped_column(Date)
