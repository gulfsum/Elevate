from tests.conftest import upgrade


def run(client, key, values, **start_kwargs):
    s = client.post("/api/assessments/sessions", json={"instrument_key": key, **start_kwargs}).json()
    for v in values:
        q = s["question"]
        s = client.post(f"/api/assessments/sessions/{s['id']}/answer", json={"item_key": q["key"], "value": v}).json()
    return s


def test_phq9_one_question_at_a_time_and_scoring(user_client):
    s = user_client.post("/api/assessments/sessions", json={"instrument_key": "phq9"}).json()
    assert s["question"]["number"] == 1 and s["total"] == 9
    s = run(user_client, "phq9", [2, 2, 1, 1, 1, 1, 1, 1, 0])  # resumes the same session
    assert s["can_complete"]
    r = user_client.post(f"/api/assessments/sessions/{s['id']}/complete").json()
    assert r["total"] == 10 and r["band"] == "Moderate" and r["validated"] is True
    assert "not a diagnosis" in r["disclaimer"]
    hist = user_client.get("/api/assessments/results").json()
    assert hist[0]["total"] == 10


def test_pause_and_resume(user_client):
    s = run(user_client, "gad7", [1, 1, 1])
    again = user_client.post("/api/assessments/sessions", json={"instrument_key": "gad7"}).json()
    assert again["id"] == s["id"] and again["position"] == 3


def test_skip_makes_score_incomplete(user_client):
    s = run(user_client, "gad7", [1, None, 1, 1, 1, 1, 1])
    r = user_client.post(f"/api/assessments/sessions/{s['id']}/complete").json()
    assert r["total"] is None and r["complete"] is False


def test_phq9_item9_triggers_safety_pause(user_client, db):
    from app.modules.safety.models import SafetyEvent

    s = run(user_client, "phq9", [1] * 8 + [2])
    assert s["status"] == "paused_for_safety" and s["safety"]["resources"]["emergency"]
    assert user_client.post(f"/api/assessments/sessions/{s['id']}/complete").status_code == 409
    r = user_client.post(f"/api/assessments/sessions/{s['id']}/safety-check", json={"response": "not_safe"}).json()
    assert r["safety"]["level"] == "urgent" and r["safety"]["kind"] == "crisis_response"
    done = user_client.post(f"/api/assessments/sessions/{s['id']}/complete").json()
    assert "safety_item_positive" in done["flags"] and done["recommend_professional"]
    events = db.query(SafetyEvent).all()
    assert {e.level for e in events} == {"elevated", "urgent"}


def test_free_plan_limits_and_licence_gating(user_client):
    cat = {c["key"]: c for c in user_client.get("/api/assessments/catalog").json()}
    assert cat["who5"]["enabled"] is False and cat["who5"]["licence_status"] == "requires_permission"
    assert cat["pcl5"]["included_in_plan"] is False
    assert user_client.post("/api/assessments/sessions", json={"instrument_key": "pcl5"}).status_code == 402
    assert user_client.post("/api/assessments/sessions", json={"instrument_key": "who5"}).status_code == 403
    assert user_client.post("/api/assessments/sessions", json={"instrument_key": "reflect_emotions"}).status_code == 402


def test_pcl5_requires_opt_in(premium_client):
    r = premium_client.post("/api/assessments/sessions", json={"instrument_key": "pcl5"})
    assert r.status_code == 409 and "never need to describe" in r.json()["detail"]
    assert premium_client.post("/api/assessments/sessions", json={"instrument_key": "pcl5", "acknowledged_opt_in": True}).status_code == 200


def test_reflective_module(premium_client):
    s = run(premium_client, "reflect_overthinking", [4, 4, 1, 1, 1, 1, 1, 4, 4])
    r = premium_client.post(f"/api/assessments/sessions/{s['id']}/complete").json()
    assert r["validated"] is False
    assert {p["theme"] for p in r["patterns_to_explore"]} == {"rumination", "catastrophising"}


def test_clinical_disable_blocks_instrument(user_client, db):
    from app.modules.assessments.models import InstrumentStatus

    db.add(InstrumentStatus(key="gad7", enabled=False, review_status="disabled"))
    db.commit()
    assert user_client.post("/api/assessments/sessions", json={"instrument_key": "gad7"}).status_code == 403


def test_answers_encrypted_at_rest(user_client, db):
    from sqlalchemy import text

    run(user_client, "gad7", [3, 2])
    raw = db.execute(text("select answers from assessment_sessions")).scalar()
    assert "gad7_1" not in raw and raw.startswith("gAAAA")
