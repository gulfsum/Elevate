"""Applies normalised payment events to local subscription state. Idempotent per event id."""
import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.modules.payments.providers import NormalisedEvent
from app.modules.subscriptions.models import BillingEvent, ProcessedWebhook, Subscription
from app.modules.subscriptions.plans import PLANS

log = logging.getLogger(__name__)


def _find_sub(db: Session, ev: NormalisedEvent) -> Subscription | None:
    if ev.subscription_id:
        s = db.query(Subscription).filter_by(provider_subscription_id=ev.subscription_id).first()
        if s:
            return s
    if ev.user_id:
        try:
            return db.query(Subscription).filter_by(user_id=uuid.UUID(ev.user_id)).first()
        except ValueError:
            return None
    if ev.customer_id:
        return db.query(Subscription).filter_by(provider_customer_id=ev.customer_id).first()
    return None


def apply_event(db: Session, ev: NormalisedEvent, record: bool = True) -> str:
    if record:
        if db.get(ProcessedWebhook, ev.id):
            return "duplicate"
        db.add(ProcessedWebhook(event_id=ev.id, provider=ev.provider, event_type=ev.raw_type or ev.type,
                                payload={"type": ev.type, "subscription_id": ev.subscription_id}))
    sub = _find_sub(db, ev)
    if ev.type == "checkout_completed":
        if not ev.user_id:
            log.warning("checkout without user reference")
            db.rollback()
            return "ignored"
        if sub is None:
            sub = Subscription(user_id=uuid.UUID(ev.user_id))
            db.add(sub)
        sub.provider = ev.provider
        sub.provider_customer_id = ev.customer_id or sub.provider_customer_id
        sub.provider_subscription_id = ev.subscription_id or sub.provider_subscription_id
        if ev.plan in PLANS:
            sub.plan = ev.plan
            sub.interval = ev.interval
        sub.status = ev.status or "active"
        sub.current_period_end = ev.period_end or sub.current_period_end
        sub.cancel_at_period_end = bool(ev.cancel_at_period_end)
        sub.past_due_since = None
        db.add(BillingEvent(user_id=sub.user_id, kind="subscribed", plan=sub.plan, provider_ref=ev.subscription_id))
    elif sub is None:
        log.warning("payment event for unknown subscription", extra={"extra_fields": {"type": ev.type}})
        db.rollback()
        return "unknown_subscription"
    elif ev.type == "subscription_updated":
        old_plan = sub.plan
        if ev.plan in PLANS:
            sub.plan, sub.interval = ev.plan, ev.interval or sub.interval
        if ev.status:
            if ev.status == "past_due" and sub.status != "past_due":
                sub.past_due_since = utcnow()
            if ev.status in ("active", "trialing"):
                sub.past_due_since = None
            sub.status = ev.status
        if ev.period_end:
            sub.current_period_end = ev.period_end
        if ev.cancel_at_period_end is not None:
            if ev.cancel_at_period_end != sub.cancel_at_period_end:
                db.add(BillingEvent(user_id=sub.user_id, kind="cancellation_scheduled" if ev.cancel_at_period_end else "resumed",
                                    plan=sub.plan, provider_ref=ev.subscription_id))
            sub.cancel_at_period_end = ev.cancel_at_period_end
        if old_plan != sub.plan:
            db.add(BillingEvent(user_id=sub.user_id, kind="plan_changed", plan=sub.plan, provider_ref=ev.subscription_id))
    elif ev.type == "subscription_deleted":
        if ev.period_end and ev.provider in ("app_store", "play_store", "revenuecat"):
            sub.current_period_end = ev.period_end   # store expiry: the paid period really has ended
        sub.status = "canceled"
        sub.cancel_at_period_end = False
        db.add(BillingEvent(user_id=sub.user_id, kind="canceled", plan=sub.plan, provider_ref=ev.subscription_id))
    elif ev.type == "invoice_paid":
        if sub.status in ("past_due", "incomplete"):
            sub.status = "active"
        sub.past_due_since = None
        db.add(BillingEvent(user_id=sub.user_id, kind="invoice_paid", plan=sub.plan, amount_minor=ev.amount_minor,
                            currency=ev.currency, provider_ref=ev.reference))
    elif ev.type == "invoice_failed":
        if sub.status != "past_due":
            sub.past_due_since = utcnow()
        sub.status = "past_due"
        db.add(BillingEvent(user_id=sub.user_id, kind="payment_failed", plan=sub.plan, amount_minor=ev.amount_minor,
                            currency=ev.currency, provider_ref=ev.reference))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return "duplicate"
    return "applied"
