"""EUNOIA Twin API. Behind a feature flag, adults only, explicit consent, mutual connection before messaging.

Reads only twin_* tables and the users table (id, created_at). See the package docstring for the boundary.
"""
import re
import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.ratelimit import limit
from app.modules.twin import matching
from app.modules.twin.models import (TwinAction, TwinBlock, TwinConnection, TwinConnectionRequest, TwinMessage, TwinProfile,
                                     TwinReport)
from app.modules.users.models import User, audit

router = APIRouter(prefix="/twin", tags=["twin"])
admin_router = APIRouter(prefix="/admin/twin", tags=["admin"])

EXPLAINER = ("EUNOIA Twin helps you discover people who share your interests in your city. Your private journal entries, "
             "wellness assessments and conversations are never used to match you with other people. You control what appears "
             "on your profile, who can discover you and whether you connect.")
HOW = {
    "uses": "Only what you type into your Twin profile: interests, music, films, hobbies, places you like, languages and your city.",
    "never": "Never your journal, companion conversations, check-ins, assessments, programmes, letters, cycle or health data.",
    "visible": "Only the fields you switch on. Your city shows as a name only. No exact location, distance or address, ever.",
    "matching": "A shared-interest percentage based on overlap between interests you both chose to list. It isn't a "
                "measure of personal or relationship compatibility.",
    "location": "You pick your city. Optionally, your device can suggest it once; the coordinates are used to find the city and then thrown away.",
    "connections": "Nobody can message you unless you accept their request. You can remove, block or report anyone at any time.",
    "disable": "Pause discovery or delete your Twin profile at any time in Twin settings. It takes effect immediately.",
    "not": "Twin is not a dating app and not a substitute for professional support.",
}
SAFETY_TIPS = ["Meet in public places and tell someone you trust where you're going.",
               "Keep chatting in EUNOIA until you feel comfortable. Never share financial details.",
               "If anything feels off, you can block and report. We review every report."]
GENDER_LABELS = {"woman": "Woman", "man": "Man", "nonbinary": "Non-binary", "undisclosed": "Prefer not to say",
                 "self_describe": "Self-describe"}
VIS_FIELDS = ("age", "gender", "city", "photo", "bio") + matching.INTEREST_FIELDS
REPORT_REASONS = ("harassment", "spam", "inappropriate", "fake_profile", "underage", "safety_concern", "other")
CONTACT_RE = re.compile(r"(https?://|www\.|\b[\w.+-]+@[\w-]+\.[\w.]+\b|(?:\+?\d[\s-]?){8,}|\b(snap|insta|whatsapp|telegram)\b)", re.I)
BANNED = re.compile(r"\b(kill yourself|kys)\b", re.I)


def _flag() -> None:
    if not get_settings().twin_enabled:
        raise HTTPException(404, "Not available.")


def _age(birth_iso: str, today: date | None = None) -> int:
    b, t = date.fromisoformat(birth_iso), today or date.today()
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


def _profile(db: Session, uid) -> TwinProfile | None:  # noqa: ANN001
    return db.get(TwinProfile, uid)


def _mine(db: Session, user: User) -> TwinProfile:
    _flag()
    p = _profile(db, user.id)
    if not p:
        raise HTTPException(409, "Set up your Twin profile first.")
    return p


def _blocked_ids(db: Session, uid) -> set:  # noqa: ANN001
    rows = db.query(TwinBlock).filter(or_(TwinBlock.blocker_id == uid, TwinBlock.blocked_id == uid)).all()
    return {r.blocked_id if r.blocker_id == uid else r.blocker_id for r in rows}


def _eligible(p: TwinProfile) -> bool:
    return p.discoverable and not p.restricted and _age(p.birth_date) >= 18


def _pair(a, b) -> tuple:  # noqa: ANN001
    return (a, b) if str(a) < str(b) else (b, a)


def _connection(db: Session, a, b) -> TwinConnection | None:  # noqa: ANN001
    x, y = _pair(a, b)
    return db.query(TwinConnection).filter_by(user_a=x, user_b=y).first()


def _d(p: TwinProfile) -> dict:
    return {"gender": p.gender, "discover": p.discover, **{f: (p.interests or {}).get(f, []) for f in matching.INTEREST_FIELDS}}


def card(me: TwinProfile, other: TwinProfile, connected: bool = False) -> dict:
    """What one person may see of another. Only fields the other person switched on. Never location detail."""
    v = other.visibility or {}
    sc = matching.compatibility(_d(me), _d(other), visible=v)
    out = {"id": str(other.user_id), "nickname": other.nickname,
           "age": _age(other.birth_date) if v.get("age", True) else None,
           "city": matching.city_label(other.city) if v.get("city", True) else None,
           "gender": (other.gender_custom if other.gender == "self_describe" else GENDER_LABELS.get(other.gender))
           if v.get("gender", False) and other.gender != "undisclosed" else None,
           "photo": other.photo if v.get("photo", True) else None, "bio": other.bio if v.get("bio", True) else None,
           "interests": {f: (other.interests or {}).get(f, []) for f in matching.INTEREST_FIELDS if v.get(f, True)},
           "compatibility": {"percent": sc.percent, "label": "Shared-interest compatibility", "shared": sc.shared},
           "headline": matching.headline(sc.shared), "connected": connected}
    return out


def _my_out(p: TwinProfile) -> dict:
    return {"nickname": p.nickname, "age": _age(p.birth_date), "city": p.city, "city_label": matching.city_label(p.city),
            "extra_city": p.extra_city, "photo": p.photo, "bio": p.bio, "gender": p.gender, "gender_custom": p.gender_custom,
            "discover": p.discover, "interests": p.interests, "visibility": p.visibility, "discoverable": p.discoverable,
            "allow_requests": p.allow_requests, "notify": p.notify, "restricted": p.restricted, "age_assurance": p.age_assurance}


@router.get("")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _flag()
    p = _profile(db, user.id)
    pending = db.query(TwinConnectionRequest).filter_by(to_id=user.id, status="pending").count() if p else 0
    return {"status": "not_started" if not p else ("paused" if not p.discoverable else "active"), "explainer": EXPLAINER, "how": HOW,
            "safety_tips": SAFETY_TIPS, "profile": _my_out(p) if p else None, "pending_requests": pending,
            "options": {"cities": {k: v[0] for k, v in matching.CITIES.items()},
                        "genders": GENDER_LABELS,
                        "discover": {"everyone": "Everyone", "women": "Women", "men": "Men", "nonbinary": "Non-binary people"},
                        "fields": list(VIS_FIELDS), "report_reasons": REPORT_REASONS},
            "demo_label": None}


class Interests(BaseModel):
    genres: list[str] = Field(default_factory=list, max_length=15)
    artists: list[str] = Field(default_factory=list, max_length=20)
    songs: list[str] = Field(default_factory=list, max_length=20)
    movies: list[str] = Field(default_factory=list, max_length=20)
    hobbies: list[str] = Field(default_factory=list, max_length=20)
    activities: list[str] = Field(default_factory=list, max_length=20)
    places: list[str] = Field(default_factory=list, max_length=20)
    social: list[str] = Field(default_factory=list, max_length=10)
    languages: list[str] = Field(default_factory=list, max_length=10)
    general: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("*")
    @classmethod
    def _clean(cls, v: list[str]) -> list[str]:
        out = []
        for x in v:
            x = " ".join(str(x).split())[:60]
            if x and x.lower() not in {o.lower() for o in out}:
                out.append(x)
        return out


class ProfileIn(BaseModel):
    nickname: str = Field(min_length=1, max_length=40)
    city: str
    extra_city: str | None = None
    photo: str | None = Field(None, max_length=400_000)
    bio: str | None = Field(None, max_length=300)
    gender: str = "undisclosed"
    gender_custom: str | None = Field(None, max_length=40)
    discover: list[str] = Field(default_factory=lambda: ["everyone"], min_length=1)
    interests: Interests = Field(default_factory=Interests)
    visibility: dict[str, bool] = Field(default_factory=dict)
    allow_requests: bool = True
    notify: bool = True

    @field_validator("photo")
    @classmethod
    def _img(cls, v: str | None) -> str | None:
        if v and not v.startswith(("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")):
            raise ValueError("Photos must be a JPEG, PNG or WebP image.")
        return v or None


class ActivateIn(ProfileIn):
    consent: bool
    birth_date: date


def _validate(body: ProfileIn) -> None:
    if body.city not in matching.CITIES or (body.extra_city and body.extra_city not in matching.CITIES):
        raise HTTPException(422, "Please choose a city from the list.")
    if body.gender not in matching.GENDERS:
        raise HTTPException(422, "Unknown option.")
    d = set(body.discover)
    if not d <= {"everyone", *matching.DISCOVER_GROUPS} or ("everyone" in d and len(d) > 1):
        raise HTTPException(422, "Choose Everyone, or one or more groups.")
    if any(k not in VIS_FIELDS for k in body.visibility):
        raise HTTPException(422, "Unknown visibility field.")
    for t in [body.nickname, body.bio or "", body.gender_custom or ""]:
        if CONTACT_RE.search(t):
            raise HTTPException(422, "For everyone's safety, please don't add contact details or links to your profile.")


def _apply(p: TwinProfile, body: ProfileIn) -> None:
    p.nickname, p.city, p.extra_city, p.photo, p.bio = body.nickname.strip(), body.city, body.extra_city, body.photo, body.bio
    p.gender = body.gender
    p.gender_custom = body.gender_custom if body.gender == "self_describe" else None
    p.discover = sorted(set(body.discover))
    p.interests = body.interests.model_dump()
    vis = {f: True for f in VIS_FIELDS}
    vis["gender"] = False                    # gender hidden unless the person turns it on
    vis.update(body.visibility)
    p.visibility = vis
    p.allow_requests, p.notify = body.allow_requests, body.notify
    p.rec_day, p.rec_ids = None, None        # changes take effect immediately


@router.post("/activate", status_code=201)
def activate(body: ActivateIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _flag()
    if not body.consent:
        raise HTTPException(422, "Twin needs your explicit consent.")
    if _age(body.birth_date.isoformat()) < 18:
        raise HTTPException(403, "EUNOIA Twin is only for adults aged 18 and over.")
    _validate(body)
    p = _profile(db, user.id) or TwinProfile(user_id=user.id)
    p.consented_at, p.birth_date, p.age_assurance, p.discoverable = datetime.now(timezone.utc), body.birth_date.isoformat(), "self_declared", True
    _apply(p, body)
    db.add(p)
    audit(db, "twin.activated", actor_id=user.id)
    db.commit()
    return _my_out(p)


@router.put("/profile")
def update_profile(body: ProfileIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _mine(db, user)
    _validate(body)
    _apply(p, body)
    db.commit()
    return _my_out(p)


class DetectIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


@router.post("/city/detect")
def detect_city(body: DetectIn):
    """Suggest a city from device coordinates. Nothing is stored or logged; only the city key is returned."""
    _flag()
    key = matching.nearest_city(body.lat, body.lon)
    return {"city": key, "label": matching.city_label(key)}


class PauseIn(BaseModel):
    paused: bool


@router.post("/pause")
def pause(body: PauseIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _mine(db, user)
    p.discoverable = not body.paused
    db.commit()
    return {"discoverable": p.discoverable}


def delete_twin_data(db: Session, uid) -> None:  # noqa: ANN001
    """Remove the Twin profile and everything social tied to it. Reports about others are kept (reporter kept as is)."""
    for c in db.query(TwinConnection).filter(or_(TwinConnection.user_a == uid, TwinConnection.user_b == uid)):
        db.delete(c)
    db.query(TwinConnectionRequest).filter(or_(TwinConnectionRequest.from_id == uid, TwinConnectionRequest.to_id == uid)).delete()
    db.query(TwinAction).filter(or_(TwinAction.user_id == uid, TwinAction.target_id == uid)).delete()
    p = db.get(TwinProfile, uid)
    if p:
        db.delete(p)


@router.delete("/profile")
def delete_profile(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _flag()
    delete_twin_data(db, user.id)
    audit(db, "twin.deleted", actor_id=user.id)
    db.commit()
    return {"ok": True}


def _candidates(db: Session, me: TwinProfile) -> list[TwinProfile]:
    """Server-side eligibility: same city (or my extra city), adult, discoverable, not restricted, mutually compatible
    discovery preferences, not blocked either way, not already connected or requested, not skipped recently."""
    cities = {me.city} | ({me.extra_city} if me.extra_city else set())
    blocked = _blocked_ids(db, me.user_id)
    skipped = {a.target_id for a in db.query(TwinAction).filter(
        TwinAction.user_id == me.user_id, TwinAction.action == "skip",
        TwinAction.created_at >= datetime.now(timezone.utc) - timedelta(days=30))}
    req = db.query(TwinConnectionRequest).filter(or_(TwinConnectionRequest.from_id == me.user_id, TwinConnectionRequest.to_id == me.user_id))
    involved = {r.to_id if r.from_id == me.user_id else r.from_id for r in req if r.status in ("pending", "accepted", "declined")}
    out = []
    for o in db.query(TwinProfile).filter(TwinProfile.city.in_(cities), TwinProfile.user_id != me.user_id,
                                          TwinProfile.discoverable.is_(True), TwinProfile.restricted.is_(False)):
        if o.user_id in blocked or o.user_id in skipped or o.user_id in involved:
            continue
        if not _eligible(o) or not matching.mutually_compatible(_d(me), _d(o)):
            continue
        out.append(o)
    return out


@router.get("/discover")
def discover(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """A small, calm set each day. No endless feed."""
    me = _mine(db, user)
    if not _eligible(me):
        return {"profiles": [], "paused": not me.discoverable, "restricted": me.restricted,
                "note": "Your discovery is paused." if not me.discoverable else "Discovery isn't available on your account right now."}
    today = date.today()
    cands = {o.user_id: o for o in _candidates(db, me)}
    # rec_ids = everyone shown today (the daily cap). Eligibility is re-checked on every request, so pausing,
    # blocking or preference changes apply immediately; newly eligible people top up until the cap is reached.
    shown = [uuid.UUID(i) for i in (me.rec_ids or [])] if me.rec_day == today else []
    cap = get_settings().twin_daily_recommendations
    if len(shown) < cap:
        def pct(o: TwinProfile) -> int:
            return matching.compatibility(_d(me), _d(o), visible=o.visibility).percent
        fresh = sorted((o for o in cands.values() if o.user_id not in shown
                        and matching.compatibility(_d(me), _d(o), visible=o.visibility).shared), key=pct, reverse=True)
        shown += [o.user_id for o in fresh[:cap - len(shown)]]
        me.rec_day, me.rec_ids = today, [str(i) for i in shown]
        db.commit()
    ids = [i for i in shown if i in cands]
    return {"profiles": [card(me, cands[i]) for i in ids], "paused": False,
            "note": "A few people a day, so it stays meaningful. Come back tomorrow for more."}


def _visible_profile(db: Session, me: TwinProfile, other_id: uuid.UUID) -> tuple[TwinProfile, bool]:
    o = _profile(db, other_id)
    if not o or o.user_id in _blocked_ids(db, me.user_id):
        raise HTTPException(404, "Not found.")
    conn = _connection(db, me.user_id, o.user_id)
    connected = bool(conn and conn.active)
    if not connected:
        eligible = (_eligible(o) and o.city in ({me.city} | ({me.extra_city} if me.extra_city else set()))
                    and matching.mutually_compatible(_d(me), _d(o)))
        pending_in = db.query(TwinConnectionRequest).filter_by(from_id=o.user_id, to_id=me.user_id, status="pending").first()
        if not eligible and not (pending_in and not o.restricted):
            raise HTTPException(404, "Not found.")
    return o, connected


@router.get("/profiles/{uid}")
def view_profile(uid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    o, connected = _visible_profile(db, me, uid)
    return card(me, o, connected)


class ActionIn(BaseModel):
    action: str


@router.post("/profiles/{uid}/action")
def act(uid: uuid.UUID, body: ActionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    if body.action not in ("skip", "save", "unsave"):
        raise HTTPException(422, "Unknown action.")
    _visible_profile(db, me, uid)
    row = db.query(TwinAction).filter_by(user_id=user.id, target_id=uid).first()
    if body.action == "unsave":
        if row:
            db.delete(row)
    else:
        row = row or TwinAction(user_id=user.id, target_id=uid)
        row.action = body.action
        db.add(row)
    db.commit()
    return {"ok": True}


@router.get("/saved")
def saved(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    out = []
    for a in db.query(TwinAction).filter_by(user_id=user.id, action="save"):
        try:
            o, c = _visible_profile(db, me, a.target_id)
            out.append(card(me, o, c))
        except HTTPException:
            continue   # no longer visible (paused, blocked, moved city, deleted)
    return out


# ---- Connections ----

class RequestIn(BaseModel):
    to_id: uuid.UUID


@router.post("/requests", status_code=201)
def send_request(body: RequestIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    if not _eligible(me):
        raise HTTPException(403, "Connection requests aren't available while discovery is paused or restricted.")
    limit(request, "twin_request", 10, 86400, ident=str(user.id))
    o, connected = _visible_profile(db, me, body.to_id)
    if connected:
        raise HTTPException(409, "You're already connected.")
    if not o.allow_requests:
        raise HTTPException(403, "This person isn't accepting requests right now.")
    prior = db.query(TwinConnectionRequest).filter(
        or_((TwinConnectionRequest.from_id == user.id) & (TwinConnectionRequest.to_id == o.user_id),
            (TwinConnectionRequest.from_id == o.user_id) & (TwinConnectionRequest.to_id == user.id))).all()
    if any(r.status == "pending" for r in prior):
        raise HTTPException(409, "There's already a request between you.")
    if any(r.status == "declined" and r.from_id == user.id for r in prior):
        raise HTTPException(409, "This request can't be sent again.")
    r = TwinConnectionRequest(from_id=user.id, to_id=o.user_id)
    db.add(r)
    db.commit()
    return {"id": str(r.id), "status": r.status}


@router.get("/requests")
def list_requests(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    blocked = _blocked_ids(db, user.id)
    inc = []
    for r in db.query(TwinConnectionRequest).filter_by(to_id=user.id, status="pending"):
        o = _profile(db, r.from_id)
        if o and r.from_id not in blocked and not o.restricted:
            inc.append({"id": str(r.id), "from": card(me, o), "created_at": r.created_at.isoformat()})
    out = [{"id": str(r.id), "to_id": str(r.to_id), "status": r.status, "created_at": r.created_at.isoformat()}
           for r in db.query(TwinConnectionRequest).filter_by(from_id=user.id) if r.to_id not in blocked]
    return {"incoming": inc, "outgoing": out}


@router.post("/requests/{rid}/{decision}")
def respond(rid: uuid.UUID, decision: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    r = db.get(TwinConnectionRequest, rid)
    if decision == "withdraw":
        if not r or r.from_id != user.id or r.status != "pending":
            raise HTTPException(404, "Not found.")
        r.status = "withdrawn"
        db.commit()
        return {"status": r.status}
    if decision not in ("accept", "decline") or not r or r.to_id != user.id or r.status != "pending":
        raise HTTPException(404, "Not found.")
    if r.from_id in _blocked_ids(db, user.id):
        raise HTTPException(404, "Not found.")
    r.status, r.responded_at = ("accepted" if decision == "accept" else "declined"), datetime.now(timezone.utc)
    conn = None
    if decision == "accept":
        a, b = _pair(r.from_id, r.to_id)
        conn = _connection(db, a, b) or TwinConnection(user_a=a, user_b=b)
        conn.active, conn.ended_at = True, None
        db.add(conn)
    db.commit()
    return {"status": r.status, "connection_id": str(conn.id) if conn else None}


def _my_conn(db: Session, user: User, cid: uuid.UUID) -> TwinConnection:
    c = db.get(TwinConnection, cid)
    if not c or user.id not in (c.user_a, c.user_b):
        raise HTTPException(404, "Not found.")
    return c


@router.get("/connections")
def connections(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    out = []
    for c in db.query(TwinConnection).filter(or_(TwinConnection.user_a == user.id, TwinConnection.user_b == user.id),
                                             TwinConnection.active.is_(True)):
        other = _profile(db, c.user_b if c.user_a == user.id else c.user_a)
        if not other:
            continue
        last = db.query(TwinMessage).filter_by(connection_id=c.id).order_by(TwinMessage.created_at.desc()).first()
        unread = db.query(TwinMessage).filter(TwinMessage.connection_id == c.id, TwinMessage.sender_id != user.id,
                                              TwinMessage.read_at.is_(None)).count()
        out.append({"id": str(c.id), "person": card(me, other, True), "since": c.created_at.isoformat(),
                    "last_message": last.body[:80] if last else None, "unread": unread})
    return out


@router.delete("/connections/{cid}")
def unmatch(cid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    c = _my_conn(db, user, cid)
    c.active, c.ended_at = False, datetime.now(timezone.utc)
    db.commit()
    return {"ok": True}


@router.get("/connections/{cid}/messages")
def messages(cid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    c = _my_conn(db, user, cid)
    rows = db.query(TwinMessage).filter_by(connection_id=c.id).order_by(TwinMessage.created_at).all()
    for m in rows:
        if m.sender_id != user.id and not m.read_at:
            m.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"active": c.active, "safety_tips": SAFETY_TIPS,
            "messages": [{"id": str(m.id), "mine": m.sender_id == user.id, "body": m.body, "at": m.created_at.isoformat()} for m in rows]}


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000)


@router.post("/connections/{cid}/messages", status_code=201)
def send_message(cid: uuid.UUID, body: MessageIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    me = _mine(db, user)
    c = _my_conn(db, user, cid)
    other = c.user_b if c.user_a == user.id else c.user_a
    if not c.active or other in _blocked_ids(db, user.id):
        raise HTTPException(403, "This conversation has ended.")
    if me.restricted:
        raise HTTPException(403, "Messaging isn't available on your account right now.")
    limit(request, "twin_msg", 30, 600, ident=str(user.id))
    text = body.body.strip()
    if BANNED.search(text):
        raise HTTPException(422, "That message breaks our community guidelines.")
    if CONTACT_RE.search(text):
        raise HTTPException(422, "For your safety, phone numbers, emails, social handles and links can't be shared in Twin.")
    recent = db.query(TwinMessage).filter(TwinMessage.sender_id == user.id,
                                          TwinMessage.created_at >= datetime.now(timezone.utc) - timedelta(minutes=10)).all()
    if sum(1 for m in recent if m.body == text) >= 2:
        raise HTTPException(429, "Looks like the same message was sent a few times. Please slow down.")
    m = TwinMessage(connection_id=c.id, sender_id=user.id, body=text)
    db.add(m)
    db.commit()
    return {"id": str(m.id), "mine": True, "body": m.body, "at": m.created_at.isoformat()}


# ---- Safety ----

@router.post("/block/{uid}")
def block(uid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    if uid == user.id:
        raise HTTPException(422, "You can't block yourself.")
    if not db.query(TwinBlock).filter_by(blocker_id=user.id, blocked_id=uid).first():
        db.add(TwinBlock(blocker_id=user.id, blocked_id=uid))
    c = _connection(db, user.id, uid)
    if c:
        c.active, c.ended_at = False, datetime.now(timezone.utc)
    db.query(TwinConnectionRequest).filter(
        or_((TwinConnectionRequest.from_id == user.id) & (TwinConnectionRequest.to_id == uid),
            (TwinConnectionRequest.from_id == uid) & (TwinConnectionRequest.to_id == user.id)),
        TwinConnectionRequest.status == "pending").update({"status": "withdrawn"}, synchronize_session=False)
    db.commit()
    return {"ok": True}


@router.delete("/block/{uid}")
def unblock(uid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    db.query(TwinBlock).filter_by(blocker_id=user.id, blocked_id=uid).delete()
    db.commit()
    return {"ok": True}


@router.get("/blocks")
def blocks(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    out = []
    for b in db.query(TwinBlock).filter_by(blocker_id=user.id):
        p = _profile(db, b.blocked_id)
        out.append({"id": str(b.blocked_id), "nickname": p.nickname if p else "Former member"})
    return out


class ReportIn(BaseModel):
    user_id: uuid.UUID
    reason: str
    details: str | None = Field(None, max_length=2000)
    block: bool = True


@router.post("/report", status_code=201)
def report(body: ReportIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _mine(db, user)
    if body.reason not in REPORT_REASONS:
        raise HTTPException(422, "Unknown reason.")
    limit(request, "twin_report", 20, 86400, ident=str(user.id))
    c = _connection(db, user.id, body.user_id)
    n = db.query(TwinMessage).filter_by(connection_id=c.id).count() if c else 0
    db.add(TwinReport(reporter_id=user.id, reported_id=body.user_id, reason=body.reason, details=body.details, message_count=n))
    db.flush()
    # Automatic restriction pending human review: an underage report, or three different people reporting.
    reporters = {r.reporter_id for r in db.query(TwinReport).filter_by(reported_id=body.user_id, status="open")}
    target = _profile(db, body.user_id)
    if target and (body.reason == "underage" or len(reporters) >= 3):
        target.restricted = True
        audit(db, "twin.auto_restricted", actor_id=None, target=str(body.user_id), reason=body.reason)
    db.commit()
    if body.block:
        block(body.user_id, db, user)
    return {"ok": True, "message": "Thank you. Our team reviews every report. You won't see this person again."}


@router.get("/export")
def export_mine(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _flag()
    return export(db, user.id)


def export(db: Session, uid) -> dict:  # noqa: ANN001
    p = db.get(TwinProfile, uid)
    if not p:
        return {"profile": None}
    convs = db.query(TwinConnection).filter(or_(TwinConnection.user_a == uid, TwinConnection.user_b == uid)).all()
    return {"profile": {**_my_out(p), "birth_date": p.birth_date, "consented_at": p.consented_at.isoformat()},
            "connections": [{"id": str(c.id), "active": c.active, "since": c.created_at.isoformat(),
                             "my_messages": [m.body for m in db.query(TwinMessage).filter_by(connection_id=c.id, sender_id=uid)]}
                            for c in convs],
            "requests_sent": db.query(TwinConnectionRequest).filter_by(from_id=uid).count(),
            "blocked": [str(b.blocked_id) for b in db.query(TwinBlock).filter_by(blocker_id=uid)]}


# ---- Moderation (admin) ----

@admin_router.get("/reports")
def admin_reports(status: str = "open", db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [{"id": str(r.id), "reason": r.reason, "details": r.details, "reported_id": str(r.reported_id) if r.reported_id else None,
             "status": r.status, "message_count": r.message_count, "created_at": r.created_at.isoformat()}
            for r in db.query(TwinReport).filter_by(status=status).order_by(TwinReport.created_at)]


class ModerateIn(BaseModel):
    status: str
    restrict: bool | None = None


@admin_router.post("/reports/{rid}")
def admin_moderate(rid: uuid.UUID, body: ModerateIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    r = db.get(TwinReport, rid)
    if not r or body.status not in ("reviewed", "actioned", "dismissed"):
        raise HTTPException(404, "Not found.")
    r.status = body.status
    if body.restrict is not None and r.reported_id:
        p = db.get(TwinProfile, r.reported_id)
        if p:
            p.restricted = body.restrict
    audit(db, "twin.moderated", actor_id=admin.id, target=str(rid), status=body.status, restrict=body.restrict)
    db.commit()
    return {"ok": True}
