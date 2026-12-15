import uuid

from sqlalchemy import ForeignKey, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, new_id


class ActivityFeedback(Base, TimestampMixin):
    """What the person did with a suggestion: accepted, skipped, saved, completed (optionally rated 1-5)."""
    __tablename__ = "activity_feedback"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    activity_key: Mapped[str] = mapped_column(String(48), index=True)
    action: Mapped[str] = mapped_column(String(16))
    rating: Mapped[int | None] = mapped_column(SmallInteger)
