"""Operational commands: python -m app.cli <command>"""
import argparse
import getpass
from datetime import timedelta

from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal, utcnow
from app.core.security import hash_password, password_problems


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed", help="Seed the evidence library (idempotent)")
    a = sub.add_parser("create-admin", help="Create an admin or clinical admin")
    a.add_argument("email")
    a.add_argument("--role", choices=["admin", "clinical_admin"], default="admin")
    a.add_argument("--name", default="Administrator")
    sub.add_parser("purge", help="Apply retention policy (expired tokens, old safety events)")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.cmd == "seed":
            from app.modules.knowledge_base.service import seed

            print(seed(db))
            from app.modules.daily_thought.service import seed as seed_thoughts

            print({"thoughts_added": seed_thoughts(db)})
        elif args.cmd == "create-admin":
            from app.modules.users.models import CONSENT_TYPES, Consent, Profile, User

            pw = getpass.getpass("Password: ")
            if problems := password_problems(pw):
                raise SystemExit(" ".join(problems))
            u = User(email=args.email.lower(), password_hash=hash_password(pw), role=args.role)
            u.profile = Profile(display_name=args.name)
            db.add(u)
            db.flush()
            for c in ("terms_and_privacy", "sensitive_data_processing"):
                db.add(Consent(user_id=u.id, consent_type=c, granted=True, version=CONSENT_TYPES[c]["version"]))
            db.commit()
            print(f"Created {args.role} {u.email}")
        elif args.cmd == "purge":
            from app.modules.safety.models import SafetyEvent
            from app.modules.users.models import RefreshToken

            n1 = db.query(RefreshToken).filter(RefreshToken.expires_at < utcnow() - timedelta(days=1)).delete()
            days = get_settings().safety_event_retention_days
            n2 = db.query(SafetyEvent).filter(SafetyEvent.created_at < utcnow() - timedelta(days=days)).delete()
            db.commit()
            print(f"Purged {n1} expired refresh tokens and {n2} safety events older than {days} days")
    finally:
        db.close()


if __name__ == "__main__":
    main()
