from sqlalchemy.orm import Session

from app.modules.users.models import CONSENT_TYPES, Consent


def current_consents(db: Session, user_id) -> dict[str, bool]:  # noqa: ANN001
    state = {k: False for k in CONSENT_TYPES}
    for c in db.query(Consent).filter_by(user_id=user_id).order_by(Consent.recorded_at):
        state[c.consent_type] = c.granted
    return state


def has_consent(db: Session, user_id, ctype: str) -> bool:  # noqa: ANN001
    row = db.query(Consent).filter_by(user_id=user_id, consent_type=ctype).order_by(Consent.recorded_at.desc()).first()
    return bool(row and row.granted)


def set_consent(db: Session, user_id, ctype: str, granted: bool) -> None:  # noqa: ANN001
    db.add(Consent(user_id=user_id, consent_type=ctype, granted=granted, version=CONSENT_TYPES[ctype]["version"]))
