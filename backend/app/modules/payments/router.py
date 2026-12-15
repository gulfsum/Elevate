import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.payments.processor import apply_event
from app.modules.payments.providers import MockProvider, NormalisedEvent, PaymentsUnavailable, StripeProvider, parse_revenuecat
from app.modules.users.models import User

router = APIRouter(prefix="/payments", tags=["payments"])
log = logging.getLogger(__name__)


@router.post("/webhooks/stripe", include_in_schema=True)
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    try:
        provider = StripeProvider()
        ev = provider.parse_webhook(payload, request.headers.get("stripe-signature"))
    except PaymentsUnavailable as e:
        raise HTTPException(503, str(e))
    except Exception:  # signature or payload error
        raise HTTPException(400, "Invalid webhook")
    if ev is None:
        return {"status": "ignored"}
    return {"status": apply_event(db, ev)}


@router.post("/webhooks/revenuecat")
async def revenuecat_webhook(request: Request, db: Session = Depends(get_db)):
    """Apple and Google in-app purchases, relayed by RevenueCat. Authenticated by the shared Authorization value."""
    expected = get_settings().revenuecat_webhook_auth
    if not expected:
        raise HTTPException(503, "In-app purchases are not configured")
    import hmac as _hmac

    if not _hmac.compare_digest(request.headers.get("authorization", ""), expected):
        raise HTTPException(401, "Invalid webhook")
    try:
        ev = parse_revenuecat(await request.json())
    except (ValueError, TypeError, KeyError):
        raise HTTPException(400, "Invalid webhook")
    if ev is None:
        return {"status": "ignored"}
    return {"status": apply_event(db, ev)}


class MockCompleteIn(BaseModel):
    token: str
    outcome: str = "confirm"  # confirm | decline


@router.post("/mock/complete")
def mock_complete(body: MockCompleteIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """DEVELOPMENT ONLY. Completes a mock checkout after explicit user confirmation."""
    if get_settings().payments_provider != "mock":
        raise HTTPException(404, "Not found")
    provider = MockProvider()
    try:
        payload = provider.verify_token(body.token)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if payload["user_id"] != str(user.id):
        raise HTTPException(403, "This checkout belongs to another account")
    if body.outcome != "confirm":
        return {"status": "declined"}
    results = [apply_event(db, ev) for ev in provider.complete_checkout_events(payload)]
    return {"status": "applied", "results": results, "mock": True}


class MockEventIn(BaseModel):
    type: str  # invoice_failed | invoice_paid | subscription_deleted | renewal
    signature: str | None = None


@router.post("/mock/simulate")
def mock_simulate(body: MockEventIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """DEVELOPMENT ONLY. Simulate provider lifecycle events (renewal, failure, cancellation) for testing."""
    s = get_settings()
    if s.payments_provider != "mock" or s.is_production:
        raise HTTPException(404, "Not found")
    from datetime import timedelta
    import uuid

    from app.core.db import utcnow
    from app.modules.subscriptions.entitlements import get_subscription

    sub = get_subscription(db, user.id)
    if not sub or not sub.provider_subscription_id:
        raise HTTPException(409, "No mock subscription")
    eid = f"mock_evt_{uuid.uuid4().hex}"
    if body.type == "renewal":
        ev = NormalisedEvent(eid, "subscription_updated", "mock", subscription_id=sub.provider_subscription_id, status="active",
                             period_end=utcnow() + timedelta(days=30))
    elif body.type in ("invoice_failed", "invoice_paid", "subscription_deleted"):
        ev = NormalisedEvent(eid, body.type, "mock", subscription_id=sub.provider_subscription_id, amount_minor=4900, currency="AED",
                             reference=f"mock_in_{uuid.uuid4().hex[:8]}")
    else:
        raise HTTPException(422, "Unknown event type")
    return {"status": apply_event(db, ev)}
