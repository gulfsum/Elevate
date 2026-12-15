from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_optional_user
from app.modules.safety import detector, service
from app.modules.safety.resources import resources_for

router = APIRouter(prefix="/safety", tags=["safety"])


@router.get("/resources")
def get_resources(country: str | None = Query(None, max_length=2), user=Depends(get_optional_user)):  # noqa: ANN001
    """Public, no sign-in, no plan check. Always available."""
    if not country and user is not None and user.profile:
        country = user.profile.country
    return resources_for(country)


class SelfReport(BaseModel):
    feeling_unsafe: bool = Field(description="User pressed 'I need help now' or answered they are not safe")


@router.post("/self-report")
def self_report(body: SelfReport, db: Session = Depends(get_db), user=Depends(get_optional_user)):  # noqa: ANN001
    level = "urgent" if body.feeling_unsafe else "elevated"
    a = detector.Assessment(level=level, categories=["self_report"])
    if user:
        service.record(db, user.id, "self_report", a)
        db.commit()
    return service.build_response(a, user.profile.country if user and user.profile else None)
