"""Field-level encryption for sensitive psychological data (journals, chat, notes, answers).

Uses MultiFernet (AES-128-CBC + HMAC-SHA256). The first key encrypts; all keys decrypt,
which allows key rotation. In development a deterministic dev key is derived so the app
runs out of the box; production refuses to start without FIELD_ENCRYPTION_KEYS.
"""
import base64
import hashlib
import json
from functools import lru_cache
from typing import Any

from cryptography.fernet import Fernet, MultiFernet
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from app.core.config import get_settings


@lru_cache
def _fernet() -> MultiFernet:
    raw = get_settings().field_encryption_keys
    keys = [k.strip() for k in raw.split(",") if k.strip()]
    if not keys:
        dev = base64.urlsafe_b64encode(hashlib.sha256(b"elevate-dev-key-not-for-production").digest())
        keys = [dev.decode()]
    return MultiFernet([Fernet(k) for k in keys])


def encrypt_str(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt_str(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()


class EncryptedText(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect):  # noqa: ANN001
        return None if value is None else encrypt_str(value)

    def process_result_value(self, value: str | None, dialect):  # noqa: ANN001
        return None if value is None else decrypt_str(value)


class EncryptedJSON(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Any, dialect):  # noqa: ANN001
        return None if value is None else encrypt_str(json.dumps(value))

    def process_result_value(self, value: str | None, dialect):  # noqa: ANN001
        return None if value is None else json.loads(decrypt_str(value))
