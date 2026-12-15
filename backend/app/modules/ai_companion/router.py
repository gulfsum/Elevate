import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core import i18n
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.ratelimit import limit
from app.modules.ai_companion import guard, prompts
from app.modules.ai_companion.llm import LLMUnavailable, get_provider
from app.modules.ai_companion.models import Conversation, Message
from app.modules.knowledge_base.service import retrieve
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.subscriptions.entitlements import user_limits
from app.modules.subscriptions.models import UsageCounter
from app.modules.users.consent import has_consent
from app.modules.users.models import User

router = APIRouter(prefix="/companion", tags=["ai_companion"])


def _period() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def _usage(db: Session, user_id) -> UsageCounter:  # noqa: ANN001
    u = db.get(UsageCounter, (user_id, _period()))
    if not u:
        u = UsageCounter(user_id=user_id, period=_period(), companion_messages=0, input_tokens=0, output_tokens=0)
        db.add(u)
        db.flush()
    return u


def _own(db: Session, user: User, cid: uuid.UUID) -> Conversation:
    c = db.get(Conversation, cid)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Conversation not found")
    return c


def _msg(m: Message) -> dict:
    return {"id": str(m.id), "role": m.role, "content": m.content, "created_at": m.created_at.isoformat(),
            "provider": m.provider, "safety_level": m.safety_level, "references": m.references, "feedback": m.feedback}


@router.get("/status")
def status(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = get_settings()
    lim = user_limits(db, user.id)["companion_messages_per_month"]
    used = _usage(db, user.id).companion_messages
    db.commit()
    return {"provider": "development-mock" if s.llm_provider == "mock" else s.llm_provider,
            "is_mock": s.llm_provider == "mock", "monthly_allowance": lim, "used_this_month": used,
            "ai_consent": has_consent(db, user.id, "ai_processing")}


@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Conversation).filter_by(user_id=user.id).order_by(Conversation.updated_at.desc()).all()
    return [{"id": str(c.id), "title": c.title or "Conversation", "updated_at": c.updated_at.isoformat()} for c in rows]


@router.post("/conversations", status_code=201)
def create_conversation(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = Conversation(user_id=user.id)
    db.add(c)
    db.commit()
    return {"id": str(c.id), "title": "New conversation", "messages": []}


@router.get("/conversations/{cid}")
def get_conversation(cid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _own(db, user, cid)
    msgs = db.query(Message).filter_by(conversation_id=c.id).order_by(Message.created_at).all()
    return {"id": str(c.id), "title": c.title or "Conversation", "messages": [_msg(m) for m in msgs]}


@router.delete("/conversations/{cid}")
def delete_conversation(cid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_own(db, user, cid))
    db.commit()
    return {"ok": True}


class SendIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


def _user_context(db: Session, user: User) -> dict:
    from app.modules.programmes.models import UserProgramme

    from app.modules.activities.catalogue import BY_KEY
    from app.modules.activities.models import ActivityFeedback
    from app.modules.programmes.models import Goal
    from app.modules.users import preferences
    from app.modules.users.consent import has_consent

    p = user.profile
    prefs = preferences.load(p)
    prog = db.query(UserProgramme).filter_by(user_id=user.id, status="active").first()
    goals = [g.title for g in db.query(Goal).filter_by(user_id=user.id, status="active").limit(5)]
    enjoyed = list(dict.fromkeys(BY_KEY[f.activity_key].title for f in db.query(ActivityFeedback).filter(
        ActivityFeedback.user_id == user.id, ActivityFeedback.action == "completed", ActivityFeedback.rating >= 4)
        .order_by(ActivityFeedback.created_at.desc()).limit(10) if f.activity_key in BY_KEY))[:4]
    style = {"gentle": "warm and gentle", "direct": "clear and practical, less cushioning",
             "listening": "mostly listening and reflecting; offer ideas only if asked"}[prefs.companion.style]
    ctx = {
        "Preferred name": p.display_name if p else None,
        "Language chosen in the app": {"ar": "Arabic", "en": "English"}[i18n.current()],
        "Preferred style": style,
        "Topics they'd rather not discuss": ", ".join(prefs.companion.avoid_topics) or None,
        "Their wellness goals": ", ".join(p.wellness_goals or []) if p else None,
        "Personal goals": "; ".join(goals) or None,
        "Activities they've enjoyed": ", ".join(enjoyed) or None,
        "Current programme": f"{prog.focus.replace('_', ' ')} ({prog.length_weeks} weeks), week {prog.current_week()}" if prog else None,
    }
    if has_consent(db, user.id, "companion_memory"):
        # Continuity across conversations, only with the person's explicit consent.
        recent = db.query(Message).join(Conversation, Message.conversation_id == Conversation.id).filter(
            Conversation.user_id == user.id, Message.role == "user", Message.safety_level == "none") \
            .order_by(Message.created_at.desc()).limit(6).all()
        ctx["Things they mentioned recently (earlier conversations)"] = " | ".join(m.content[:160] for m in reversed(recent)) or None
    return ctx


@router.post("/conversations/{cid}/messages")
def send(cid: uuid.UUID, body: SendIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    limit(request, "companion", 20, 60, ident=str(user.id))
    c = _own(db, user, cid)
    country = user.profile.country if user.profile else None

    # 1. Deterministic safety check FIRST, independent of plan, consent or AI availability.
    risk = detector.assess_text(body.content)
    safety.record(db, user.id, "companion", risk)
    safety_payload = safety.build_response(risk, country)
    user_msg = Message(conversation_id=c.id, role="user", content=body.content, safety_level=risk.level)
    db.add(user_msg)
    if not c.title:
        c.title = body.content[:60]

    if risk.is_urgent:
        reply = Message(conversation_id=c.id, role="safety", content=safety.CRISIS_MESSAGE, provider="safety-protocol",
                        safety_level="urgent")
        db.add(reply)
        db.commit()
        return {"user_message": _msg(user_msg), "reply": _msg(reply), "safety": safety_payload}

    # 2. Consent and plan checks (never applied to the safety response above).
    if not has_consent(db, user.id, "ai_processing"):
        db.commit()
        raise HTTPException(403, "To use the AI companion, please allow AI processing in Settings > Privacy.")
    usage = _usage(db, user.id)
    allowance = user_limits(db, user.id)["companion_messages_per_month"]
    if usage.companion_messages >= allowance:
        db.commit()
        if allowance == 0:
            raise HTTPException(402, "The AI companion is included in Premium and Elite plans.")
        raise HTTPException(402, "You've reached this month's companion allowance. It resets at the start of next month.")

    # 3. Retrieval-augmented generation over approved content only.
    snippets = retrieve(db, body.content)
    system = prompts.SYSTEM_PROMPT + "\n\n" + prompts.user_context_block(_user_context(db, user)) + "\n\n" + prompts.reference_block(snippets)
    if risk.needs_support:
        system += "\n\n" + prompts.SAFETY_ADDENDUM
    history = db.query(Message).filter(Message.conversation_id == c.id, Message.role.in_(["user", "assistant"])) \
        .order_by(Message.created_at.desc()).limit(get_settings().llm_context_messages).all()
    history = list(reversed(history))
    messages = [{"role": m.role, "content": m.content} for m in history if m.id != user_msg.id]
    messages.append({"role": "user", "content": body.content})
    # The API requires the first message to be from the user.
    while messages and messages[0]["role"] != "user":
        messages.pop(0)

    try:
        provider = get_provider()
        result = provider.complete(system, messages)
    except LLMUnavailable as e:
        db.commit()
        raise HTTPException(503, str(e))

    text = result.text
    flags = guard.check(text) if text else []
    if result.refused or not text:
        flags.append("model_refusal")
        text = guard.FALLBACK
    elif flags:
        text = guard.FALLBACK
    reply = Message(conversation_id=c.id, role="assistant", content=text, provider=result.provider,
                    guard_flags=flags, references=[s["slug"] for s in snippets],
                    input_tokens=result.input_tokens, output_tokens=result.output_tokens)
    db.add(reply)
    usage.companion_messages += 1
    usage.input_tokens += result.input_tokens
    usage.output_tokens += result.output_tokens
    db.commit()
    return {"user_message": _msg(user_msg), "reply": _msg(reply), "safety": safety_payload,
            "references": [{"slug": s["slug"], "title": s["title"], "type": s["type"]} for s in snippets]}


class FeedbackIn(BaseModel):
    helpful: bool


@router.post("/messages/{mid}/feedback")
def feedback(mid: uuid.UUID, body: FeedbackIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = db.get(Message, mid)
    if not m or m.role != "assistant":
        raise HTTPException(404, "Message not found")
    _own(db, user, m.conversation_id)
    m.feedback = 1 if body.helpful else -1
    db.commit()
    return {"ok": True}
