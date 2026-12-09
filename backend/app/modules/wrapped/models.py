"""EUNOIA Wrapped: a monthly story built from the person's own records. Private by default."""
import uuid

from sqlalchemy import JSON, Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON
from app.core.db import Base, TimestampMixin, new_id


class WrappedPreferences(Base, TimestampMixin):
    __tablename__ = "wrapped_preferences"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    sources: Mapped[dict] = mapped_column(JSON)


class MonthlyWrapped(Base, TimestampMixin):
    __tablename__ = "monthly_wrapped"
    __table_args__ = (UniqueConstraint("user_id", "month"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    month: Mapped[str] = mapped_column(String(7))
    metrics: Mapped[dict] = mapped_column(EncryptedJSON)     # WrappedMetrics
    slides: Mapped[list] = mapped_column(EncryptedJSON)      # WrappedSlides
    saved: Mapped[bool] = mapped_column(Boolean, default=False)


class WrappedShareSettings(Base, TimestampMixin):
    """Which slides the person explicitly chose to make shareable. Empty by default."""
    __tablename__ = "wrapped_share_settings"
    wrapped_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("monthly_wrapped.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    slide_keys: Mapped[list] = mapped_column(JSON, default=list)
