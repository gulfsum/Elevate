from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db, utcnow
from app.core.deps import get_current_user
from app.core.ratelimit import client_ip, limit
from app.core.security import verify_password
from app.modules.auth.router import _clear_session, user_out
from app.modules.users import preferences
from app.modules.users.consent import current_consents, set_consent
from app.modules.users.models import CONSENT_TYPES, User, audit

router = APIRouter(prefix="/users", tags=["users"])

AGE_RANGES = ("18-24", "25-34", "35-44", "45-54", "55-64", "65+")
LANGUAGES = ("en", "ar")
GOALS = ("self_esteem", "confidence", "anxiety", "overthinking", "social_anxiety", "low_mood", "motivation", "stress",
         "burnout", "sleep", "trauma", "feeling_safe", "relationships", "boundaries", "trust", "emotions", "anger", "grief",
         "purpose", "self_understanding")


class OnboardingIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    age_range: Literal["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
    language: Literal["en", "ar"] = "en"
    country: str = Field("AE", min_length=2, max_length=2)
    wellness_goals: list[str] = Field(default_factory=list, max_length=10)
    current_challenges: list[str] = Field(default_factory=list, max_length=10)  # optional, skippable
    therapy_experience: str | None = Field(None, max_length=1000)  # optional
    development_goals: list[str] = Field(default_factory=list, max_length=5)
    programme_intensity: Literal["light", "standard", "intensive"] = "standard"
    daily_minutes: int = Field(15, ge=5, le=120)
    consent_ai_processing: bool = False
    consent_research: bool = False
    consent_reminders: bool = False
    acknowledged_not_emergency_service: bool


def _profile_out(user: User, db: Session) -> dict:
    p = user.profile
    return {**user_out(user), "age_range": p.age_range, "wellness_goals": p.wellness_goals,
            "current_challenges": p.current_challenges, "therapy_experience": p.therapy_experience,
            "development_goals": p.development_goals, "programme_intensity": p.programme_intensity,
            "daily_minutes": p.daily_minutes, "consents": current_consents(db, user.id)}


@router.post("/onboarding")
def onboarding(body: OnboardingIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Users under 18 are not supported (age ranges start at 18); this needs legal review per market."""
    if not body.acknowledged_not_emergency_service:
        raise HTTPException(422, "Please confirm you understand Project Elevate is not an emergency service.")
    p = user.profile
    p.display_name = body.display_name.strip()
    p.age_range, p.language, p.country = body.age_range, body.language, body.country.upper()
    p.wellness_goals = [g for g in body.wellness_goals if g in GOALS]
    p.current_challenges = [g for g in body.current_challenges if g in GOALS]
    p.therapy_experience = body.therapy_experience or None
    p.development_goals = [g.strip()[:120] for g in body.development_goals if g.strip()]
    p.programme_intensity, p.daily_minutes = body.programme_intensity, body.daily_minutes
    p.onboarding_completed_at = utcnow()
    set_consent(db, user.id, "ai_processing", body.consent_ai_processing)
    set_consent(db, user.id, "research_and_model_training", body.consent_research)
    set_consent(db, user.id, "email_reminders", body.consent_reminders)
    db.commit()
    return _profile_out(user, db)


@router.get("/me")
def me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _profile_out(user, db)


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(None, min_length=1, max_length=80)
    language: Literal["en", "ar"] | None = None
    country: str | None = Field(None, min_length=2, max_length=2)
    wellness_goals: list[str] | None = None
    programme_intensity: Literal["light", "standard", "intensive"] | None = None
    daily_minutes: int | None = Field(None, ge=5, le=120)


@router.patch("/me")
def update_me(body: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = user.profile
    data = body.model_dump(exclude_none=True)
    if "wellness_goals" in data:
        data["wellness_goals"] = [g for g in data["wellness_goals"] if g in GOALS]
    if "country" in data:
        data["country"] = data["country"].upper()
    for k, v in data.items():
        setattr(p, k, v)
    db.commit()
    return _profile_out(user, db)


class ConsentIn(BaseModel):
    consent_type: str
    granted: bool


@router.post("/consents")
def update_consent(body: ConsentIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.consent_type not in CONSENT_TYPES:
        raise HTTPException(422, "Unknown consent type")
    if CONSENT_TYPES[body.consent_type]["required"] and not body.granted:
        raise HTTPException(409, "This consent is required to use the service. To withdraw it, delete your account.")
    set_consent(db, user.id, body.consent_type, body.granted)
    audit(db, "consent.updated", actor_id=user.id, ip=client_ip(request), consent_type=body.consent_type, granted=body.granted)
    db.commit()
    return current_consents(db, user.id)


@router.get("/me/preferences")
def get_preferences(user: User = Depends(get_current_user)):
    return preferences.load(user.profile).model_dump()


@router.put("/me/preferences")
def put_preferences(body: preferences.Preferences, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not user.profile:
        raise HTTPException(409, "Finish onboarding first.")
    user.profile.preferences = body.model_dump()
    db.commit()
    return body.model_dump()


@router.get("/me/journey")
def get_journey(user: User = Depends(get_current_user)):
    return preferences.journey(user.created_at, preferences.load(user.profile))


@router.get("/me/notification-messages")
def notification_messages(user: User = Depends(get_current_user)):
    """The exact wording notifications use, so people can see there are no streaks or guilt."""
    return preferences.NOTIFICATION_MESSAGES


@router.get("/me/export")
def export_data(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Full export of the user's data in machine-readable JSON (data portability)."""
    limit(request, "export", 5, 3600, ident=str(user.id))
    from app.modules.ai_companion.models import Conversation, Message
    from app.modules.assessments.models import AssessmentResult, AssessmentSession
    from app.modules.journaling.models import JournalEntry
    from app.modules.mood_tracking.models import MoodEntry
    from app.modules.programmes.models import ActivityCompletion, Goal, UserProgramme
    from app.modules.safety.models import SafetyEvent
    from app.modules.subscriptions.models import BillingEvent, Subscription
    from app.modules.activities.models import ActivityFeedback
    from app.modules.cycle.router import export as cycle_export
    from app.modules.comfort.router import export as comfort_export
    from app.modules.letters.router import export as letters_export
    from app.modules.soundtrack.router import export as soundtrack_export
    from app.modules.twin.router import export as twin_export
    from app.modules.wrapped.router import export as wrapped_export
    from app.modules.inner_map.router import export as inner_map_export
    from app.modules.support_circle.router import export as support_export
    from app.modules.daily_thought.models import DailyThoughtShown, ThoughtFavourite
    from app.modules.users.models import Consent

    def rows(model, **flt):  # noqa: ANN001
        out = []
        for r in db.query(model).filter_by(**flt):
            d = {}
            for c in r.__table__.columns:
                v = getattr(r, c.key)
                d[c.key] = v.isoformat() if hasattr(v, "isoformat") else (str(v) if c.key.endswith("id") and v is not None else v)
            out.append(d)
        return out

    convs = db.query(Conversation).filter_by(user_id=user.id).all()
    data = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": {"email": user.email, "created_at": user.created_at.isoformat()},
        "profile": _profile_out(user, db),
        "consent_history": rows(Consent, user_id=user.id),
        "mood_entries": rows(MoodEntry, user_id=user.id),
        "journal_entries": rows(JournalEntry, user_id=user.id),
        "assessment_sessions": rows(AssessmentSession, user_id=user.id),
        "assessment_results": rows(AssessmentResult, user_id=user.id),
        "programmes": rows(UserProgramme, user_id=user.id),
        "activity_completions": rows(ActivityCompletion, user_id=user.id),
        "goals": rows(Goal, user_id=user.id),
        "conversations": [{"id": str(c.id), "title": c.title, "messages": rows(Message, conversation_id=c.id)} for c in convs],
        "safety_events": rows(SafetyEvent, user_id=user.id),
        "subscription": rows(Subscription, user_id=user.id),
        "billing_history": rows(BillingEvent, user_id=user.id),
        "daily_thoughts_shown": rows(DailyThoughtShown, user_id=user.id),
        "favourite_thoughts": rows(ThoughtFavourite, user_id=user.id),
        "activity_feedback": rows(ActivityFeedback, user_id=user.id),
        "womens_wellness": cycle_export(db, user.id),
        "soundtrack": soundtrack_export(db, user.id),
        "comfort_list": comfort_export(db, user.id),
        "letters": letters_export(db, user.id),
        "wrapped": wrapped_export(db, user.id),
        "inner_map": inner_map_export(db, user.id),
        **support_export(db, user.id),
        "twin": twin_export(db, user.id),
    }
    audit(db, "privacy.export", actor_id=user.id, ip=client_ip(request))
    db.commit()
    return data


class DeleteIn(BaseModel):
    password: str
    confirm: Literal["DELETE"]


@router.post("/me/delete")
def delete_account(body: DeleteIn, request: Request, response: Response, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    """Permanent deletion. Cancels any paid subscription immediately, then removes all personal data
    (cascade). An audit record keeps only that a deletion happened, with no personal data."""
    limit(request, "delete", 5, 3600, ident=str(user.id))
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(400, "Password is incorrect.")
    from app.modules.payments.providers import PaymentsUnavailable, get_provider
    from app.modules.subscriptions.entitlements import get_subscription

    sub = get_subscription(db, user.id)
    if sub and sub.provider_subscription_id and sub.status in ("active", "trialing", "past_due"):
        try:
            get_provider().cancel_immediately(sub.provider_subscription_id)
        except PaymentsUnavailable:
            raise HTTPException(503, "We couldn't cancel your subscription with the payment provider. Please try again.")
    audit(db, "privacy.account_deleted", actor_id=None, ip=None)
    from app.modules.twin.router import delete_twin_data
    delete_twin_data(db, user.id)   # removes them from every recommendation, request and conversation
    db.delete(user)
    db.commit()
    _clear_session(response)
    return {"ok": True}
