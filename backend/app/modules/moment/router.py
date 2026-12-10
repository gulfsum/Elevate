"""I Need a Moment and the Audio Companion. Public and free: urgent support is never behind a plan or a sign-in."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_optional_user
from app.core.ratelimit import limit
from app.modules.evidence import service as content
from app.modules.moment.audio import SCRIPTS
from app.modules.moment.flows import FLOWS, ORDER, QUESTION
from app.modules.safety import detector
from app.modules.safety import service as safety

router = APIRouter(prefix="/moment", tags=["moment"])
audio_router = APIRouter(prefix="/audio", tags=["audio"])


@router.get("")
def options(db: Session = Depends(get_db)):
    gone = content.withdrawn(db)
    return {"question": QUESTION,
            "options": [{"key": k, "label": FLOWS[k]["label"]} for k in ORDER if f"moment.{k}" not in gone],
            "not_safe": {"label": "I might not be safe", "href": "/help"},
            "note": "EUNOIA is not an emergency service. If you are in danger, call your local emergency number."}


@router.get("/{key}")
def flow(key: str, db: Session = Depends(get_db)):
    if key not in FLOWS or f"moment.{key}" in content.withdrawn(db):
        raise HTTPException(404, "This option isn't available.")
    f = FLOWS[key]
    return {"key": key, "label": f["label"], "steps": f["steps"], "version": f["version"],
            "review": content.status_of(db, f"moment.{key}")}


class CheckIn(BaseModel):
    text: str = Field(max_length=5000)


@router.post("/check")
def check(body: CheckIn, request: Request, db: Session = Depends(get_db), user=Depends(get_optional_user)):  # noqa: ANN001
    """Safety check for anything typed in a moment flow. The text itself is never stored or logged."""
    limit(request, "moment-check", 60, 3600)
    risk = detector.assess_text(body.text)
    if user:
        safety.record(db, user.id, "moment", risk)
        db.commit()
    return {"safety": safety.build_response(risk, user.profile.country if user and user.profile else None)}


@audio_router.get("")
def scripts(db: Session = Depends(get_db)):
    gone = content.withdrawn(db)
    return [{k: v for k, v in s.items() if k != "segments"} for s in SCRIPTS.values() if f"audio.{s['key']}" not in gone]


@audio_router.get("/{key}")
def script(key: str, db: Session = Depends(get_db)):
    if key not in SCRIPTS or f"audio.{key}" in content.withdrawn(db):
        raise HTTPException(404, "Not found")
    return SCRIPTS[key]
