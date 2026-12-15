"""Turns a risk assessment into a deterministic, clinically-reviewable response."""
from sqlalchemy.orm import Session

from app.modules.safety.detector import Assessment
from app.modules.safety.models import SafetyEvent
from app.modules.safety.resources import resources_for

CRISIS_MESSAGE = (
    "I'm really glad you told me. What you're describing sounds serious, and you deserve support from a person "
    "right now, not only from an app.\n\n"
    "If you might act on these thoughts, or you're in danger, please call emergency services now or go to the "
    "nearest emergency department.\n\n"
    "If you can, reach out to someone you trust and let them know how you're feeling, and ask them to stay with you. "
    "A crisis line can also talk with you right now. The numbers are shown below.\n\n"
    "I'm an AI, so I can't call anyone for you or check on you, but I'm still here while you reach out."
)

SUPPORT_MESSAGE = (
    "It sounds like you're carrying a lot right now. If things feel like too much, talking to a professional or a "
    "support line can help. Support options are shown below, and they're always free here."
)

CHECK_IN_MESSAGE = "If any of this changes and you start to feel unsafe, support is available at any time."


def build_response(assessment: Assessment, country: str | None) -> dict | None:
    if assessment.level == "none":
        return None
    kind = {"urgent": "crisis_response", "elevated": "support_banner", "check_in": "check_in"}[assessment.level]
    message = {"urgent": CRISIS_MESSAGE, "elevated": SUPPORT_MESSAGE, "check_in": CHECK_IN_MESSAGE}[assessment.level]
    return {
        "level": assessment.level,
        "kind": kind,
        "categories": assessment.categories,
        "message": message,
        "resources": resources_for(country),
        "pause_recommendations": assessment.level == "urgent",
    }


def record(db: Session, user_id, source: str, assessment: Assessment) -> None:  # noqa: ANN001
    if assessment.level == "none":
        return
    kind = {"urgent": "crisis_response", "elevated": "support_banner", "check_in": "check_in"}[assessment.level]
    db.add(SafetyEvent(user_id=user_id, source=source, level=assessment.level, categories=assessment.categories, response_shown=kind))


def has_recent_urgent(db: Session, user_id, days: int = 14) -> bool:  # noqa: ANN001
    from datetime import timedelta

    from app.core.db import utcnow

    return db.query(SafetyEvent).filter(
        SafetyEvent.user_id == user_id, SafetyEvent.level == "urgent", SafetyEvent.created_at > utcnow() - timedelta(days=days)
    ).first() is not None
