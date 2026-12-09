import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedText
from app.core.db import Base, TimestampMixin, new_id


class MoodEntry(Base, TimestampMixin):
    __tablename__ = "mood_entries"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    entry_date: Mapped[date] = mapped_column(Date, index=True)
    mood: Mapped[int] = mapped_column(SmallInteger)        # 1-10, higher = better
    stress: Mapped[int] = mapped_column(SmallInteger)      # 1-10, higher = more stressed
    energy: Mapped[int] = mapped_column(SmallInteger)      # 1-10
    sleep_quality: Mapped[int] = mapped_column(SmallInteger)  # 1-10
    motivation: Mapped[int] = mapped_column(SmallInteger)  # 1-10
    anxiety: Mapped[int] = mapped_column(SmallInteger)     # 1-10, higher = more anxious
    note: Mapped[str | None] = mapped_column(EncryptedText)
