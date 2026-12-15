import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://elevate:elevate@localhost:5432/elevate_test")
os.environ["ENVIRONMENT"] = "test"
os.environ["REDIS_URL"] = ""
os.environ["LLM_PROVIDER"] = "mock"
os.environ["PAYMENTS_PROVIDER"] = "mock"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.core.ratelimit import reset_memory  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.knowledge_base.service import seed  # noqa: E402

PASSWORD = "Calm-Waters-2026"


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _clean():
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    db = SessionLocal()
    seed(db, approve_for_dev=True)
    from app.modules.daily_thought.service import seed as seed_thoughts

    seed_thoughts(db)
    db.close()
    reset_memory()
    yield


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


def make_client() -> TestClient:
    c = TestClient(app)
    c.headers.update({"x-elevate-csrf": "1"})
    return c


@pytest.fixture
def client():
    return make_client()


def register(client: TestClient, email: str = "user@example.com", name: str = "Sam", onboard: bool = True, ai: bool = True) -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": PASSWORD, "display_name": name,
                                                "accept_terms": True, "accept_sensitive_data": True})
    assert r.status_code == 201, r.text
    if onboard:
        r2 = client.post("/api/users/onboarding", json={
            "display_name": name, "age_range": "25-34", "language": "en", "country": "AE",
            "wellness_goals": ["anxiety", "self_esteem"], "programme_intensity": "standard", "daily_minutes": 15,
            "consent_ai_processing": ai, "acknowledged_not_emergency_service": True})
        assert r2.status_code == 200, r2.text
    return r.json()


def upgrade(client: TestClient, plan: str = "premium", interval: str = "month") -> None:
    r = client.post("/api/subscriptions/checkout", json={"plan": plan, "interval": interval})
    assert r.status_code == 200, r.text
    token = r.json()["checkout_url"].split("token=")[1]
    r = client.post("/api/payments/mock/complete", json={"token": token, "outcome": "confirm"})
    assert r.status_code == 200, r.text


@pytest.fixture
def user_client(client):
    register(client)
    return client


@pytest.fixture
def premium_client(client):
    register(client)
    upgrade(client, "premium")
    return client
