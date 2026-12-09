"""Imports every model so SQLAlchemy metadata (and Alembic autogenerate) sees all tables."""
from app.modules.ai_companion.models import Conversation, Message  # noqa: F401
from app.modules.assessments.models import AssessmentResult, AssessmentSession, InstrumentStatus  # noqa: F401
from app.modules.journaling.models import JournalEntry  # noqa: F401
from app.modules.knowledge_base.models import Article, EvidenceSource, Intervention  # noqa: F401
from app.modules.mood_tracking.models import MoodEntry  # noqa: F401
from app.modules.programmes.models import ActivityCompletion, Goal, ProgrammeTemplateStatus, UserProgramme  # noqa: F401
from app.modules.safety.models import SafetyEvent  # noqa: F401
from app.modules.subscriptions.models import BillingEvent, ProcessedWebhook, Subscription, UsageCounter  # noqa: F401
from app.modules.users.models import AuditLog, Consent, Profile, RefreshToken, User  # noqa: F401
