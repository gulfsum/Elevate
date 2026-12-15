import logging

from sqlalchemy import text

from tests.conftest import PASSWORD, upgrade

MOOD = {"mood": 6, "stress": 4, "energy": 5, "sleep_quality": 7, "motivation": 5, "anxiety": 3}


def test_mood_persists_and_free_limit(user_client):
    r = user_client.post("/api/mood", json=MOOD | {"note": "decent day"})
    assert r.status_code == 201
    assert user_client.post("/api/mood", json=MOOD).status_code == 402  # free: one check-in a day
    hist = user_client.get("/api/mood?days=7").json()
    assert len(hist) == 1 and hist[0]["note"] == "decent day"


def test_progress_uses_real_data(premium_client):
    for _ in range(3):
        premium_client.post("/api/mood", json=MOOD)
    ov = premium_client.get("/api/progress/overview").json()
    this_week = ov["measured"]["mood_weekly"][-1]
    assert this_week["entries"] == 3 and this_week["mood"] == 6.0
    rep = premium_client.get("/api/progress/weekly-report").json()
    assert rep["measured"]["checkins"] == 3 and rep["interpretation"]["source"] == "rule-based"
    assert premium_client.get("/api/progress/monthly-report").status_code == 402


def test_assessment_trend_with_meaningful_change(premium_client):
    from tests.test_assessments import run

    for vals in ([3] * 8 + [0], [1] * 8 + [0]):
        s = run(premium_client, "phq9", vals)
        premium_client.post(f"/api/assessments/sessions/{s['id']}/complete")
    trend = next(t for t in premium_client.get("/api/progress/overview").json()["measured"]["assessments"] if t["instrument"] == "phq9")
    assert trend["change"]["delta"] == -16 and trend["change"]["meets_meaningful_change_threshold"] is True


def test_journal_safety_detection_and_encryption(user_client, db):
    r = user_client.post("/api/journal", json={"body": "Some nights I think about hurting myself"}).json()
    assert r["safety"]["level"] == "urgent"
    raw = db.execute(text("select body from journal_entries")).scalar()
    assert "hurting" not in raw
    ev = db.execute(text("select * from safety_events")).mappings().one()
    assert "hurting" not in str(dict(ev))  # no user text stored in safety events


def test_export_contains_all_user_data(premium_client):
    premium_client.post("/api/journal", json={"body": "exported entry"})
    premium_client.post("/api/mood", json=MOOD)
    data = premium_client.get("/api/users/me/export").json()
    assert data["journal_entries"][0]["body"] == "exported entry"
    assert data["mood_entries"] and data["subscription"] and data["consent_history"]


def test_account_deletion_removes_everything(premium_client, db):
    premium_client.post("/api/journal", json={"body": "to be deleted"})
    cid = premium_client.post("/api/companion/conversations").json()["id"]
    premium_client.post(f"/api/companion/conversations/{cid}/messages", json={"content": "hello there"})
    assert premium_client.post("/api/users/me/delete", json={"password": "wrong-Pass1", "confirm": "DELETE"}).status_code == 400
    assert premium_client.post("/api/users/me/delete", json={"password": PASSWORD, "confirm": "DELETE"}).status_code == 200
    for table in ("users", "profiles", "journal_entries", "messages", "conversations", "subscriptions", "consents", "billing_events"):
        assert db.execute(text(f"select count(*) from {table}")).scalar() == 0, table
    assert premium_client.get("/api/auth/me").status_code == 401


def test_required_consent_cannot_be_withdrawn_without_deletion(user_client):
    r = user_client.post("/api/users/consents", json={"consent_type": "sensitive_data_processing", "granted": False})
    assert r.status_code == 409
    r = user_client.post("/api/users/consents", json={"consent_type": "ai_processing", "granted": False})
    assert r.json()["ai_processing"] is False


def test_logs_never_contain_sensitive_content(user_client, caplog):
    caplog.set_level(logging.INFO)
    user_client.post("/api/journal", json={"body": "UNIQUE-SECRET-PHRASE"})
    user_client.post("/api/auth/login", json={"email": "user@example.com", "password": PASSWORD})
    assert "UNIQUE-SECRET-PHRASE" not in caplog.text and PASSWORD not in caplog.text


def test_onboarding_requires_emergency_acknowledgement(client):
    from tests.conftest import register

    register(client, onboard=False)
    r = client.post("/api/users/onboarding", json={"display_name": "S", "age_range": "25-34",
                                                   "acknowledged_not_emergency_service": False})
    assert r.status_code == 422
