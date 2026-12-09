"""Women's Wellness: estimates, consent gating, encryption at rest, deletion."""
from datetime import date, timedelta

from sqlalchemy import text

from app.modules.cycle.calc import Period, cycle_lengths, estimates

T = date(2026, 12, 9)


def test_cycle_lengths_ignore_implausible_gaps():
    ps = [Period(date(2026, 1, 1)), Period(date(2026, 1, 29)), Period(date(2026, 4, 30)), Period(date(2026, 5, 28))]
    assert cycle_lengths(ps) == [28, 28]


def test_estimates_from_history():
    ps = [Period(date(2026, 9, 1), date(2026, 9, 5)), Period(date(2026, 9, 30), date(2026, 10, 4)),
          Period(date(2026, 10, 29), date(2026, 11, 2)), Period(date(2026, 11, 27), date(2026, 12, 1))]
    e = estimates(ps, T)
    assert e["average_cycle_length"] == 29 and e["average_period_length"] == 5
    assert e["estimated_next_start"] == "2026-12-26" and e["days_until_next"] == 17
    assert e["day_in_cycle"] == 13 and e["estimated_phase"] == "follicular" and "estimated" in e["phase_label"]
    assert e["irregular"] is False and "estimates" in e["disclaimer"] and "contraception" in e["disclaimer"]


def test_estimates_flag_irregular_late_and_low_confidence():
    ps = [Period(date(2026, 8, 1)), Period(date(2026, 8, 23)), Period(date(2026, 9, 30)), Period(date(2026, 10, 25))]
    e = estimates(ps, T)
    assert e["irregular"] is True and e["confidence"] == "low"
    assert e["late_by_days"] > 0 and e["estimated_phase"] == "unknown"
    one = estimates([Period(T - timedelta(days=2))], T, typical_cycle=30)
    assert one["average_cycle_length"] == 30 and one["estimated_phase"] == "menstrual" and one["confidence"] == "low"
    assert estimates([], T)["has_data"] is False


def test_feature_is_off_until_explicit_consent(user_client):
    assert user_client.get("/api/wellness/cycle").json()["enabled"] is False
    assert user_client.post("/api/wellness/cycle/periods", json={"start_date": "2026-12-01"}).status_code == 403
    assert user_client.post("/api/wellness/cycle/enable", json={"consent": False}).status_code == 422
    r = user_client.post("/api/wellness/cycle/enable", json={"consent": True, "typical_cycle_length": 30})
    assert r.json()["enabled"] is True
    assert user_client.get("/api/users/me").json()["consents"]["cycle_tracking"] is True


def test_logging_estimates_and_encryption_at_rest(user_client, db):
    user_client.post("/api/wellness/cycle/enable", json={"consent": True})
    start = date.today() - timedelta(days=40)
    user_client.post("/api/wellness/cycle/periods", json={"start_date": start.isoformat(), "end_date": (start + timedelta(days=4)).isoformat(),
                                                          "flow": "medium", "symptoms": ["cramps"], "notes": "rough first day"})
    r = user_client.post("/api/wellness/cycle/periods", json={"start_date": (start + timedelta(days=28)).isoformat()})
    assert r.status_code == 201
    s = r.json()
    assert s["estimates"]["average_cycle_length"] == 28 and len(s["periods"]) == 2
    assert user_client.post("/api/wellness/cycle/periods", json={"start_date": start.isoformat()}).status_code == 409
    assert user_client.post("/api/wellness/cycle/periods", json={"start_date": "2099-01-01"}).status_code == 422
    assert user_client.post("/api/wellness/cycle/periods", json={"start_date": start.isoformat(), "symptoms": ["made_up"]}).status_code == 422
    user_client.post("/api/wellness/cycle/logs", json={"log_date": date.today().isoformat(), "energy": 2, "cramps": 1})
    logs = user_client.post("/api/wellness/cycle/logs", json={"log_date": date.today().isoformat(), "energy": 4}).json()["logs"]
    assert len(logs) == 1 and logs[0]["energy"] == 4
    raw = db.execute(text("SELECT start_date, details FROM cycle_periods")).all()
    assert all(start.isoformat() not in str(r) and "rough" not in str(r) and "cramps" not in str(r) for r in raw)


def test_disable_keeps_or_deletes_data(user_client, db):
    user_client.post("/api/wellness/cycle/enable", json={"consent": True})
    user_client.post("/api/wellness/cycle/periods", json={"start_date": (date.today() - timedelta(days=3)).isoformat()})
    off = user_client.post("/api/wellness/cycle/disable", json={"delete_data": False}).json()
    assert off["enabled"] is False and db.execute(text("SELECT count(*) FROM cycle_periods")).scalar() == 1
    assert user_client.post("/api/wellness/cycle/logs", json={"log_date": date.today().isoformat()}).status_code == 403
    user_client.post("/api/wellness/cycle/enable", json={"consent": True})
    user_client.delete("/api/wellness/cycle/data")
    assert db.execute(text("SELECT count(*) FROM cycle_periods")).scalar() == 0
    assert user_client.get("/api/users/me").json()["consents"]["cycle_tracking"] is False


def test_other_users_cannot_touch_periods(user_client):
    from tests.conftest import make_client, register

    user_client.post("/api/wellness/cycle/enable", json={"consent": True})
    pid = user_client.post("/api/wellness/cycle/periods", json={"start_date": date.today().isoformat()}).json()["periods"][0]["id"]
    other = make_client()
    register(other, email="other@example.com")
    other.post("/api/wellness/cycle/enable", json={"consent": True})
    assert other.delete(f"/api/wellness/cycle/periods/{pid}").status_code == 404
