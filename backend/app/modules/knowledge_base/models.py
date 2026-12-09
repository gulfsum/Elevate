import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, new_id, utcnow

CONTENT_STATUSES = ("draft", "in_review", "approved", "retired")
EVIDENCE_QUALITY = ("high", "moderate", "low", "emerging", "expert_consensus")

intervention_sources = Table(
    "intervention_sources", Base.metadata,
    Column("intervention_id", ForeignKey("interventions.id", ondelete="CASCADE"), primary_key=True),
    Column("source_id", ForeignKey("evidence_sources.id", ondelete="CASCADE"), primary_key=True),
)


class EvidenceSource(Base, TimestampMixin):
    __tablename__ = "evidence_sources"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    citation: Mapped[str] = mapped_column(Text)
    organisation: Mapped[str | None] = mapped_column(String(128))
    source_type: Mapped[str] = mapped_column(String(32))  # guideline | systematic_review | meta_analysis | rct | book | instrument
    year: Mapped[int | None] = mapped_column(Integer)
    url: Mapped[str | None] = mapped_column(String(512))
    # Source-verification workflow: a human must open the source and confirm the citation and claim.
    verification_status: Mapped[str] = mapped_column(String(24), default="unverified")  # unverified | verified | rejected
    verified_by: Mapped[uuid.UUID | None] = mapped_column()
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verification_notes: Mapped[str | None] = mapped_column(Text)


class Intervention(Base, TimestampMixin):
    __tablename__ = "interventions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    modality: Mapped[str] = mapped_column(String(48))  # cbt, behavioural_activation, act, dbt_skills, mindfulness, ...
    description: Mapped[str] = mapped_column(Text)
    intended_use: Mapped[str] = mapped_column(Text)
    evidence_summary: Mapped[str] = mapped_column(Text)
    evidence_quality: Mapped[str] = mapped_column(String(24))
    limitations: Mapped[str] = mapped_column(Text)
    cautions: Mapped[str] = mapped_column(Text)
    requires_professional: Mapped[bool] = mapped_column(Boolean, default=False)
    self_guided_steps: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(16), default="draft", index=True)
    authored_by: Mapped[str | None] = mapped_column(String(128))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column()
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    sources: Mapped[list[EvidenceSource]] = relationship(secondary=intervention_sources, lazy="selectin")


class Article(Base, TimestampMixin):
    """Psychoeducation library entry."""
    __tablename__ = "articles"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String(96), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)  # markdown
    topic: Mapped[str] = mapped_column(String(48), index=True)
    tier: Mapped[str] = mapped_column(String(16), default="free")  # free | premium | elite
    reading_minutes: Mapped[int] = mapped_column(Integer, default=4)
    intervention_slug: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="draft", index=True)
    authored_by: Mapped[str | None] = mapped_column(String(128))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column()
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
