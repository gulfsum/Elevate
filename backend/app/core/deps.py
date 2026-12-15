import uuid

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import decode_access_token
from app.modules.users.models import User

ACCESS_COOKIE = "elevate_access"
REFRESH_COOKIE = "elevate_refresh"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def csrf_guard(request: Request) -> None:
    """Cookies are SameSite=Lax; additionally require a custom header on state-changing
    requests. Browsers cannot send custom headers cross-site without a CORS preflight."""
    if request.method in UNSAFE_METHODS and request.headers.get("x-elevate-csrf") != "1":
        raise HTTPException(status_code=403, detail="Missing CSRF header")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(ACCESS_COOKIE)
    auth = request.headers.get("authorization", "")
    if not token and auth.lower().startswith("bearer "):
        token = auth[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not signed in")
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Session expired")
    user = db.get(User, uuid.UUID(payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account unavailable")
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    try:
        return get_current_user(request, db)
    except HTTPException:
        return None


def require_roles(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return checker


require_admin = require_roles("admin")
require_clinical = require_roles("clinical_admin", "admin")
require_clinical_reviewer = require_roles("clinical_admin")  # approvals: clinicians only
