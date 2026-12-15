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
from app.modules.activities.models import ActivityFeedback  # noqa: F401,E402
from app.modules.cycle.models import CycleDayLog, CyclePeriod, CycleSettings  # noqa: F401,E402
from app.modules.daily_thought.models import DailyThoughtShown, Thought, ThoughtFavourite  # noqa: F401,E402
from app.modules.soundtrack.models import DailyPlaylist, MusicConnection, MusicOAuthState, MusicPreferences, MusicRecommendation, SavedTrack  # noqa: F401,E402
from app.modules.comfort.models import ComfortCategory, ComfortItem, ComfortRevisit  # noqa: F401,E402
from app.modules.letters.models import MonthlyLetter, MonthlyLetterPermission, MonthlyReflectionSource  # noqa: F401,E402
from app.modules.wrapped.models import MonthlyWrapped, WrappedPreferences, WrappedShareSettings  # noqa: F401,E402
from app.modules.twin.models import TwinAction, TwinBlock, TwinConnection, TwinConnectionRequest, TwinMessage, TwinProfile, TwinReport  # noqa: F401,E402
from app.modules.evidence.models import ContentItem  # noqa: F401,E402
from app.modules.inner_map.models import InnerMapEntry, InnerMapObservation  # noqa: F401,E402
from app.modules.support_circle.models import MaintenancePlan, SupportContact, WeeklyReflection  # noqa: F401,E402
from app.modules.beta.models import Feedback, UsageEvent, WaitlistEntry  # noqa: F401,E402
