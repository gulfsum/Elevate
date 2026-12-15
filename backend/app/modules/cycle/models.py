"""Women's Wellness data. Opt-in, behind its own consent. Dates, symptoms and notes are all encrypted at rest."""
import uuid

from sqlalchemy import Boolean, ForeignKey, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedJSON, EncryptedText
from app.core.db import Base, TimestampMixin, new_id


class CycleSettings(Base, TimestampMixin):
    __tablename__ = "cycle_settings"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    typical_cycle_length: Mapped[int] = mapped_column(SmallInteger, default=28)
    typical_period_length: Mapped[int] = mapped_column(SmallInteger, default=5)


class CyclePeriod(Base, TimestampMixin):
    __tablename__ = "cycle_periods"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    start_date: Mapped[str] = mapped_column(EncryptedText)          # ISO date, encrypted
    end_date: Mapped[str | None] = mapped_column(EncryptedText)
    details: Mapped[dict | None] = mapped_column(EncryptedJSON)       # flow, symptoms, notes


class CycleDayLog(Base, TimestampMixin):
    __tablename__ = "cycle_day_logs"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    log_date: Mapped[str] = mapped_column(EncryptedText)
    details: Mapped[dict] = mapped_column(EncryptedJSON)              # mood, energy, sleep, cramps, symptoms, notes
