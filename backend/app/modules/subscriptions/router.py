from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.payments.processor import apply_event
from app.modules.payments.providers import PaymentsUnavailable, get_provider
from app.modules.subscriptions.entitlements import effective_plan, get_subscription
from app.modules.subscriptions.models import BillingEvent
from app.modules.subscriptions.plans import PLANS, TIER_ORDER, plan_limits, public_catalog
from app.modules.users.models import User, audit

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


@router.get("/plans")
def plans():
    return {"currency": "AED", "plans": public_catalog(),
            "safety_note": "Crisis and safety resources are free on every plan and never behind a paywall."}


def _limits_out(limits: dict) -> dict:
    return {k: (sorted(v) if isinstance(v, set) else v) for k, v in limits.items()}


@router.get("/me")
def my_subscription(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.core.config import get_settings

    sub = get_subscription(db, user.id)
    plan = effective_plan(sub)
    beta = get_settings().beta_premium and plan == "free"
    if beta:
        plan = "premium"
    return {
        "beta": beta,
        "effective_plan": plan, "limits": _limits_out(plan_limits(plan)),
        "subscription": None if not sub else {
            "plan": sub.plan, "interval": sub.interval, "status": sub.status, "provider": sub.provider,
            "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
            "cancel_at_period_end": sub.cancel_at_period_end,
            "past_due_since": sub.past_due_since.isoformat() if sub.past_due_since else None},
        "payments_mode": get_settings().payments_provider,
    }



class CheckoutIn(BaseModel):
    plan: Literal["premium", "elite"]
    interval: Literal["month", "year"] = "month"


@router.post("/checkout")
def checkout(body: CheckoutIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sub = get_subscription(db, user.id)
    if sub and effective_plan(sub) != "free" and sub.status in ("active", "trialing", "past_due"):
        raise HTTPException(409, "You already have a subscription. Use change plan instead.")
    try:
        url = get_provider().create_checkout(str(user.id), user.email, body.plan, body.interval,
                                             sub.provider_customer_id if sub else None)
    except PaymentsUnavailable as e:
        raise HTTPException(503, str(e))
    return {"checkout_url": url}


class ChangeIn(BaseModel):
    plan: Literal["premium", "elite"]
    interval: Literal["month", "year"] = "month"


@router.post("/change")
def change_plan(body: ChangeIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sub = get_subscription(db, user.id)
    if not sub or not sub.provider_subscription_id or sub.status not in ("active", "trialing", "past_due"):
        raise HTTPException(409, "No active subscription to change.")
    if sub.plan == body.plan and sub.interval == body.interval:
        raise HTTPException(409, "You're already on this plan.")
    try:
        ev = get_provider().change_plan(sub.provider_subscription_id, body.plan, body.interval)
    except PaymentsUnavailable as e:
        raise HTTPException(503, str(e))
    apply_event(db, ev)
    audit(db, "billing.plan_change", actor_id=user.id,
          direction="upgrade" if TIER_ORDER[body.plan] > TIER_ORDER[sub.plan] else "downgrade_or_interval")
    db.commit()
    return my_subscription(db, user)


@router.post("/cancel")
def cancel(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """One step, no retention maze. Access continues until the end of the paid period."""
    sub = get_subscription(db, user.id)
    if not sub or not sub.provider_subscription_id or sub.status not in ("active", "trialing", "past_due"):
        raise HTTPException(409, "No active subscription to cancel.")
    try:
        ev = get_provider().set_cancel_at_period_end(sub.provider_subscription_id, True)
    except PaymentsUnavailable as e:
        raise HTTPException(503, str(e))
    apply_event(db, ev)
    return my_subscription(db, user)


@router.post("/resume")
def resume(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sub = get_subscription(db, user.id)
    if not sub or not sub.cancel_at_period_end:
        raise HTTPException(409, "Nothing to resume.")
    try:
        ev = get_provider().set_cancel_at_period_end(sub.provider_subscription_id, False)
    except PaymentsUnavailable as e:
        raise HTTPException(503, str(e))
    apply_event(db, ev)
    return my_subscription(db, user)


@router.get("/billing-history")
def billing_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(BillingEvent).filter_by(user_id=user.id).order_by(BillingEvent.created_at.desc()).limit(100)
    return [{"id": str(b.id), "kind": b.kind, "plan": b.plan, "amount": (b.amount_minor / 100) if b.amount_minor is not None else None,
             "currency": b.currency, "reference": b.provider_ref, "created_at": b.created_at.isoformat()} for b in rows]
