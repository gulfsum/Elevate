from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import utcnow
from app.modules.subscriptions.models import ACTIVE_STATUSES, Subscription
from app.modules.subscriptions.plans import plan_limits


def effective_plan(sub: Subscription | None) -> str:
    """Which plan's features the user currently has.

    - active/trialing: the paid plan
    - past_due: keep access for a short grace period while payment is retried
    - canceled with time left in the paid period: keep access until period end
    - anything else: free
    """
    if not sub or sub.plan == "free":
        return "free"
    now = utcnow()
    if sub.status in ACTIVE_STATUSES:
        if sub.current_period_end and sub.current_period_end < now - timedelta(days=1):
            return "free"  # stale record: provider never renewed
        return sub.plan
    if sub.status == "past_due" and sub.past_due_since:
        if now - sub.past_due_since <= timedelta(days=get_settings().payment_grace_days):
            return sub.plan
    if sub.status == "canceled" and sub.current_period_end and sub.current_period_end > now:
        return sub.plan
    return "free"


def get_subscription(db: Session, user_id) -> Subscription | None:  # noqa: ANN001
    return db.query(Subscription).filter_by(user_id=user_id).one_or_none()


def user_plan(db: Session, user_id) -> str:  # noqa: ANN001
    plan = effective_plan(get_subscription(db, user_id))
    if plan == "free" and get_settings().beta_premium:
        return "premium"   # invite-only beta: Premium features are free while the beta runs
    return plan


def user_limits(db: Session, user_id) -> dict:  # noqa: ANN001
    return plan_limits(user_plan(db, user_id))
