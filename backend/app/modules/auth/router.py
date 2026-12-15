import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db, utcnow
from app.core.deps import ACCESS_COOKIE, REFRESH_COOKIE, get_current_user
from app.core.ratelimit import client_ip, limit
from app.core.security import (create_access_token, hash_password, hash_token, new_refresh_token, password_problems,
                               verify_password)
from app.modules.users.models import CONSENT_TYPES, Consent, Profile, RefreshToken, User, audit

router = APIRouter(prefix="/auth", tags=["auth"])

# Dummy hash so failed logins for unknown emails take the same time as wrong passwords.
_DUMMY_HASH = hash_password("timing-equaliser-Password1")


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    accept_terms: bool
    accept_sensitive_data: bool
    invite_code: str | None = Field(default=None, max_length=64)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


def is_mobile(request: Request) -> bool:
    return request.headers.get("x-elevate-client") == "mobile"


def _set_session(response: Response, db: Session, user: User, request: Request, family_id: uuid.UUID | None = None) -> dict:
    """Web: tokens in httpOnly cookies. Mobile (X-Elevate-Client: mobile): tokens returned in the body
    for secure device storage (iOS Keychain / Android Keystore), no cookies."""
    s = get_settings()
    raw, hashed = new_refresh_token()
    db.add(RefreshToken(user_id=user.id, token_hash=hashed, family_id=family_id or uuid.uuid4(),
                        expires_at=utcnow() + timedelta(days=s.refresh_token_days),
                        user_agent=(request.headers.get("user-agent") or "")[:255]))
    access = create_access_token(str(user.id), user.role)
    if is_mobile(request):
        return {"access_token": access, "refresh_token": raw, "token_type": "bearer", "expires_in": s.access_token_minutes * 60}
    common = dict(httponly=True, secure=s.cookie_secure, samesite="lax", domain=s.cookie_domain)
    response.set_cookie(ACCESS_COOKIE, access, max_age=s.access_token_minutes * 60, path="/", **common)
    response.set_cookie(REFRESH_COOKIE, raw, max_age=s.refresh_token_days * 86400, path="/api/auth", **common)
    return {}


def _clear_session(response: Response) -> None:
    s = get_settings()
    response.delete_cookie(ACCESS_COOKIE, path="/", domain=s.cookie_domain)
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth", domain=s.cookie_domain)


def user_out(user: User) -> dict:
    p = user.profile
    return {"id": str(user.id), "email": user.email, "role": user.role, "display_name": p.display_name if p else None,
            "onboarding_completed": bool(p and p.onboarding_completed_at), "country": p.country if p else None,
            "language": p.language if p else "en"}


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    limit(request, "register", 20, 3600)  # a beta group often signs up together on one Wi-Fi
    if not (body.accept_terms and body.accept_sensitive_data):
        raise HTTPException(422, "Please accept the terms and the processing of wellbeing data to create an account.")
    codes = get_settings().invite_codes
    if codes and (body.invite_code or "").strip().lower() not in codes:
        raise HTTPException(403, "EUNOIA is invite-only for now. Please enter the invite code you were sent.")
    problems = password_problems(body.password)
    if problems:
        raise HTTPException(422, " ".join(problems))
    email = body.email.lower()
    if db.query(User).filter_by(email=email).first():
        # Do not reveal account existence in detail; generic message.
        raise HTTPException(409, "An account with this email may already exist. Try signing in.")
    user = User(email=email, password_hash=hash_password(body.password))
    user.profile = Profile(display_name=body.display_name.strip())
    db.add(user)
    db.flush()
    for ctype in ("terms_and_privacy", "sensitive_data_processing"):
        db.add(Consent(user_id=user.id, consent_type=ctype, granted=True, version=CONSENT_TYPES[ctype]["version"]))
    audit(db, "auth.register", actor_id=user.id, ip=client_ip(request))
    tokens = _set_session(response, db, user, request)
    db.commit()
    return user_out(user) | tokens


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    limit(request, "login", 10, 300)
    limit(request, "login-email", 10, 900, ident=body.email.lower())
    user = db.query(User).filter_by(email=body.email.lower()).first()
    ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok or not user.is_active:
        audit(db, "auth.login_failed", ip=client_ip(request))
        db.commit()
        raise HTTPException(401, "Email or password is incorrect.")
    user.last_login_at = utcnow()
    audit(db, "auth.login", actor_id=user.id, ip=client_ip(request))
    tokens = _set_session(response, db, user, request)
    db.commit()
    return user_out(user) | tokens


class RefreshIn(BaseModel):
    refresh_token: str | None = None


@router.post("/refresh")
def refresh(request: Request, response: Response, body: RefreshIn | None = None, db: Session = Depends(get_db)):
    limit(request, "refresh", 60, 300)
    raw = request.cookies.get(REFRESH_COOKIE) or (body.refresh_token if body else None)
    if not raw:
        raise HTTPException(401, "Not signed in")
    tok = db.query(RefreshToken).filter_by(token_hash=hash_token(raw)).first()
    if not tok:
        raise HTTPException(401, "Session expired")
    if tok.revoked_at is not None:
        # Reuse of a rotated token: assume theft, revoke the whole family.
        db.query(RefreshToken).filter_by(family_id=tok.family_id).update({"revoked_at": utcnow()})
        audit(db, "auth.refresh_reuse_detected", actor_id=tok.user_id, ip=client_ip(request))
        db.commit()
        _clear_session(response)
        raise HTTPException(401, "Session expired")
    if tok.expires_at < utcnow():
        raise HTTPException(401, "Session expired")
    user = db.get(User, tok.user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "Account unavailable")
    tok.revoked_at = utcnow()
    tokens = _set_session(response, db, user, request, family_id=tok.family_id)
    db.commit()
    return user_out(user) | tokens


@router.post("/logout")
def logout(request: Request, response: Response, body: RefreshIn | None = None, db: Session = Depends(get_db)):
    raw = request.cookies.get(REFRESH_COOKIE) or (body.refresh_token if body else None)
    if raw:
        tok = db.query(RefreshToken).filter_by(token_hash=hash_token(raw)).first()
        if tok:
            db.query(RefreshToken).filter_by(family_id=tok.family_id).update({"revoked_at": utcnow()})
            db.commit()
    _clear_session(response)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)


@router.post("/change-password")
def change_password(body: ChangePasswordIn, request: Request, response: Response, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    limit(request, "change-password", 5, 900, ident=str(user.id))
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    problems = password_problems(body.new_password)
    if problems:
        raise HTTPException(422, " ".join(problems))
    user.password_hash = hash_password(body.new_password)
    db.query(RefreshToken).filter_by(user_id=user.id).update({"revoked_at": utcnow()})
    audit(db, "auth.password_changed", actor_id=user.id, ip=client_ip(request))
    tokens = _set_session(response, db, user, request)
    db.commit()
    return {"ok": True} | tokens
