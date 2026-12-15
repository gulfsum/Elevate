"""EUNOIA 4.0: pathways, evidence registry, governance, adaptive engine, reflections, Inner Map, Moment, Support Circle,
maintenance plan, audio, outcomes and safety escalation."""
import ast
import pathlib
import re
from datetime import date, timedelta

import pytest

from app.core.config import get_settings
from app.modules.evidence.registry import SOURCES, TECHNIQUES
from app.modules.moment.audio import SCRIPTS
from app.modules.moment.flows import FLOWS, ORDER
from app.modules.programmes import adaptive
from app.modules.programmes.pathways import METHOD, PATHWAYS, SESSIONS, build_pathway_plan, build_summary, steps_for
from app.modules.users.models import User
from tests.conftest import register, upgrade

APP = pathlib.Path(__file__).resolve().parents[1] / "app"


# Content quality ---------------------------------------------------------------------------------------------

def test_six_distinct_pathways_with_six_full_sessions():
    assert [p.letter for p in PATHWAYS.values()] == list("ABCDEF")
    for p in PATHWAYS.values():
        assert len(p.sessions) == 6 and [s.week for s in p.sessions] == list(range(1, 7))
        assert p.objective and p.for_whom and p.boundary and p.expect
        assert p.sessions[-1].technique == "maintenance_planning" or p.key == "understanding_past"


def test_every_session_is_complete_and_placeholder_free():
    bad = re.compile(r"lorem|todo|tbd|placeholder|xxx|\.\.\.\s*$", re.I)
    for s in SESSIONS.values():
        texts = [s.title, s.objective, s.intro, s.understand, s.recognize, s.recognize_prompt, s.how, s.apply, s.reflect,
                 s.carry, s.closing, s.review_lead, s.outside.title, s.outside.activity, s.outside.why, s.outside.reflect,
                 *s.learn, *s.examples, *s.practice, *s.short]
        for t in texts:
            assert t and t.strip() and not bad.search(t), (s.id, t)
        assert len(s.understand.split()) >= 50, s.id            # a real explanation, not a one-liner
        assert 3 <= len(s.practice) <= 6 and len(s.short) == 3
        assert len(s.examples) >= 3 and len(s.learn) >= 3
        assert s.technique in TECHNIQUES


def test_no_generic_repeated_questions():
    for field in ("reflect", "recognize_prompt", "review_lead"):
        values = [getattr(s, field) for s in SESSIONS.values()]
        assert len(values) == len(set(values)), field
    assert len({s.outside.activity for s in SESSIONS.values()}) == len(SESSIONS)


def test_registry_is_complete_and_references_are_real_keys():
    for t in TECHNIQUES.values():
        assert t.origin in ("evidence_supported", "evidence_informed", "eunoia_created")
        assert t.approach and t.purpose and t.population and t.evidence_note and t.limitations and t.contraindications
        assert t.review_status == "pending_clinical_review" and t.last_review_date is None and t.version
        assert all(k in SOURCES for k in t.sources)
        for a in t.alternatives:
            assert TECHNIQUES[a].intensity <= t.intensity
        assert t.intensity <= 2
    # a technique with no sources must say evidence is limited, never imply support
    for t in TECHNIQUES.values():
        if not t.sources:
            assert t.origin == "eunoia_created" and "limited" in t.evidence_note.lower()
    for k, s in SOURCES.items():
        assert s["citation"] and s["type"], k


def test_pathway_d_never_processes_trauma():
    d = PATHWAYS["understanding_past"]
    forbidden = re.compile(r"(describe|write about|recall|remember|go back to|relive|picture|imagine) (what happened|the "
                           r"(event|trauma|memory|incident)|your (trauma|memory|memories))|exposure|eye movement|"
                           r"tapping|bilateral|trauma narrative", re.I)
    for s in d.sessions:
        asks = [s.recognize_prompt, s.reflect, s.review_lead, s.apply, s.outside.activity, s.outside.reflect, *s.practice, *s.short]
        for t in asks:
            assert not forbidden.search(t), (s.id, t)
        assert s.technique not in ("behavioural_experiment", "balanced_thinking")
    assert "not trauma therapy" in d.boundary and d.professional_note
    assert "never be asked to describe or remember" in d.expect


def test_pathway_c_says_wellbeing_not_treatment():
    c = PATHWAYS["finding_way_back"]
    assert "not treatment for depression" in c.boundary


def test_no_cure_or_therapist_claims_anywhere():
    claim = re.compile(r"\b(cure[sd]?|guarantee[sd]?|clinically proven|licensed therapist|your therapist is EUNOIA)\b", re.I)
    for s in SESSIONS.values():
        for t in (s.understand, s.how, s.closing, s.carry, s.intro):
            assert not claim.search(t), (s.id, t)


# Plans and screens -------------------------------------------------------------------------------------------

def test_plan_shape_stores_ids_only():
    plan = build_pathway_plan("finding_calm")
    assert plan["length_weeks"] == 6 and plan["pathway"] and plan["days_per_week"] == 3
    for w in plan["weeks"]:
        assert [d["activities"][0]["kind"] for d in w["days"]] == ["method", "outside", "weekly_review"]
        assert all("understand" not in a for d in w["days"] for a in d["activities"])


def test_method_screens_follow_the_eunoia_method():
    act = {"kind": "method", "session_id": "A.1"}
    full = steps_for(act, {}, "full", "pending_clinical_review")
    parts = [s["part"] for s in full if s["type"] == "method"]
    assert tuple(parts) == METHOD
    assert full[0]["review"]["status_label"] == "Wellness guide by EUNOIA" and full[0]["review"]["note"]
    short = steps_for(act, {}, "short", "pending_clinical_review")
    assert [s.get("part") for s in short if s["type"] == "method"] == ["learn", "practice", "carry_forward"]
    assert len(short) < len(full)


def test_body_alternative_first_when_requested():
    act = {"kind": "method", "session_id": "B.2"}
    pr = next(s for s in steps_for(act, {"reduce_body_focus": True}, "full", "x") if s.get("part") == "practice")
    assert pr["alternative"] and pr["alternative_first"]


def test_weekly_summary_uses_only_own_words():
    out = build_summary({"learned": " I notice my critic at night ", "helped": "", "next": "Walks"})
    assert out == "What I learned: I notice my critic at night\nNext week: Walks"


# API journeys ------------------------------------------------------------------------------------------------

def _start(c, focus="finding_yourself", **kw):
    r = c.post("/api/programmes", json={"focus": focus, "length_weeks": 6, **kw})
    assert r.status_code == 201, r.text
    return r.json()


def test_free_user_gets_week_one_then_upgrade(user_client):
    p = _start(user_client)
    pid = p["id"]
    assert p["length_weeks"] == 6 and p["pathway"]
    s = user_client.get(f"/api/programmes/{pid}/sessions/1/1").json()
    assert s["pathway"] and s["kind"] == "method" and s["steps"][1]["part"] == "understand"
    assert user_client.get(f"/api/programmes/{pid}/sessions/2/1").status_code == 402
    assert user_client.post(f"/api/programmes/{pid}/sessions/2/1/complete", json={}).status_code == 402
    j = user_client.get("/api/programmes/current/journey").json()
    assert j["plan_limited"] and j["weeks"][1]["sessions"][0]["status"] == "upgrade"
    upgrade(user_client)
    assert user_client.get(f"/api/programmes/{pid}/sessions/2/1").status_code == 200


def test_progression_save_resume_and_weekly_reflection(premium_client):
    c = premium_client
    pid = _start(c)["id"]
    path = f"/api/programmes/{pid}/sessions/1/1"
    assert c.put(f"{path}/progress", json={"step": 3, "answers": {"recognize": "the mirror one", "_variant": "full"}}).json()["step"] == 3
    again = c.get(path).json()
    assert again["progress"]["step"] == 3 and again["progress"]["answers"]["recognize"] == "the mirror one"
    done = c.post(f"{path}/complete", json={"answers": {"reflect": "harsh", "useful": 3, "feel": 7}}).json()
    assert done["ok"] and done["journey"]["next_session"]["day"] == 2
    assert done["journey"]["next_session"]["type"] == "Life outside the screen"
    c.post(f"/api/programmes/{pid}/sessions/1/2/complete", json={"answers": {"q0": "it went ok", "feel": 7}})
    r = c.post(f"/api/programmes/{pid}/sessions/1/3/complete",
               json={"answers": {"lead": "you're careless", "helped": "the kind friend question"}})
    assert r.status_code == 200
    refl = c.get("/api/reflections/weekly").json()
    assert len(refl) == 1 and refl[0]["week"] == 1 and "What helped: the kind friend question" in refl[0]["summary"]
    rid = refl[0]["id"]
    assert c.put(f"/api/reflections/weekly/{rid}", json={"summary": "My own words"}).json()["summary"] == "My own words"
    assert c.delete(f"/api/reflections/weekly/{rid}").json()["ok"]
    j = c.get("/api/programmes/current/journey").json()
    assert j["completed_sessions"] == 3 and j["next_session"]["week"] == 2


def test_skipped_weekly_reflection(premium_client):
    pid = _start(premium_client)["id"]
    premium_client.post(f"/api/programmes/{pid}/sessions/1/3/complete", json={"answers": {}})
    r = premium_client.get("/api/reflections/weekly").json()
    assert r[0]["skipped"] and r[0]["summary"] is None


def test_short_variant_and_preferences(premium_client):
    c = premium_client
    pid = _start(c, session_length="short")["id"]
    s = c.get(f"/api/programmes/{pid}/sessions/1/1").json()
    assert s["variant"] == "short"
    assert c.get(f"/api/programmes/{pid}/sessions/1/1?variant=full").json()["variant"] == "full"
    v = c.post(f"/api/programmes/{pid}/adjust", json={"action": "preferences", "pace": "gentle", "slow_down": True}).json()
    assert v["preferences"]["pace"] == "gentle" and v["preferences"]["session_length"] == "short"
    assert c.get("/api/programmes/current/journey").json()["adaptive"]["action"] == "offer_short"
    assert c.post(f"/api/programmes/{pid}/adjust", json={"action": "change_intensity", "intensity": "intensive"}).status_code == 422


def test_gentle_pace_halves_the_calendar(db):
    from app.modules.programmes.models import UserProgramme
    p = UserProgramme(length_weeks=6, start_date=date.today() - timedelta(days=15), preferences={"pace": "gentle"})
    assert p.current_week() == 2
    p.preferences = {}
    assert p.current_week() == 3


def test_legacy_programmes_still_work(premium_client):
    r = premium_client.post("/api/programmes", json={"focus": "anxiety", "length_weeks": 8, "intensity": "light"})
    assert r.status_code == 201 and not r.json()["pathway"]


# Adaptive engine ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("case", [
    dict(prefs={}, history=[], last_active=date.today(), recent_moods=[], urgent_recent=False),
    dict(prefs={"slow_down": True}, history=[], last_active=date.today(), recent_moods=[], urgent_recent=False),
    dict(prefs={}, history=[{"feel": 1}, {"feel": 3}], last_active=date.today(), recent_moods=[], urgent_recent=False),
    dict(prefs={}, history=[], last_active=date.today() - timedelta(days=10), recent_moods=[], urgent_recent=False),
    dict(prefs={}, history=[{"useful": 1, "technique": "balanced_thinking"}], last_active=date.today(), recent_moods=[],
         urgent_recent=False),
    dict(prefs={}, history=[], last_active=date.today(), recent_moods=["struggling"], urgent_recent=False),
    dict(prefs={}, history=[], last_active=date.today(), recent_moods=[], urgent_recent=True),
])
def test_adaptive_engine_never_escalates(case):
    out = adaptive.adapt(**case, next_technique="balanced_thinking")
    assert out["action"] in adaptive.ACTIONS
    assert out["variant"] in ("full", "short")
    if out["alternative"]:
        assert TECHNIQUES[out["alternative"]].intensity <= TECHNIQUES["balanced_thinking"].intensity


def test_adaptive_specific_rules():
    t = date.today()
    worse = adaptive.adapt(prefs={}, history=[{"feel": 1}, {"feel": 3}], last_active=t, recent_moods=[], urgent_recent=False,
                           next_technique=None)
    assert worse["action"] == "suggest_pause" and worse["offer_professional"]
    back = adaptive.adapt(prefs={}, history=[], last_active=t - timedelta(days=9), recent_moods=[], urgent_recent=False,
                          next_technique=None)
    assert back["welcome_back"] and "nothing to catch up" in back["message"]
    alt = adaptive.adapt(prefs={}, history=[{"useful": 1, "technique": "balanced_thinking"}], last_active=t, recent_moods=[],
                         urgent_recent=False, next_technique=None)
    assert alt["action"] == "offer_alternative" and alt["alternative"] == "self_compassion_break"


def test_adaptive_uses_no_ai():
    src = (APP / "modules/programmes/adaptive.py").read_text()
    assert "llm" not in src.lower() and "ai_companion" not in src


# Inner Map ---------------------------------------------------------------------------------------------------

def test_inner_map_crud_privacy_and_patterns(client):
    register(client, "a@example.com")
    e = {"situation": "Meeting", "situation_tags": ["Work or study"], "thoughts": "I'll mess up", "emotions": ["Anxious"],
         "helped_tags": ["A walk"]}
    ids = [client.post("/api/inner-map/entries", json=e).json()["id"] for _ in range(4)]
    p = client.get("/api/inner-map/patterns").json()
    assert not p["ready"] and p["needed"] == 1 and p["suggestions"] == []
    client.post("/api/inner-map/entries", json={**e, "emotions": ["Sad"], "situation_tags": ["Evening"]})
    p = client.get("/api/inner-map/patterns").json()
    assert p["ready"] and all(s["kind"] == "suggestion" for s in p["suggestions"])
    assert "4 of your 5 entries" in p["suggestions"][0]["text"] and "Work or study" in p["suggestions"][0]["text"]
    assert "not a diagnosis" in p["note"]
    o = client.post("/api/inner-map/observations", json={"text": "Mondays are hard"}).json()
    assert o["source"] == "user"
    assert client.get("/api/inner-map/patterns").json()["observations"][0]["text"] == "Mondays are hard"
    upd = client.put(f"/api/inner-map/entries/{ids[0]}", json={**e, "thoughts": "Maybe it'll be fine"}).json()
    assert upd["thoughts"] == "Maybe it'll be fine"
    # someone else cannot see or touch it
    from tests.conftest import make_client
    other = make_client()
    register(other, "b@example.com")
    assert other.get("/api/inner-map/entries").json() == []
    assert other.delete(f"/api/inner-map/entries/{ids[0]}").status_code == 404
    assert client.delete(f"/api/inner-map/entries/{ids[0]}").json()["ok"]
    assert client.delete("/api/inner-map").json()["ok"] and client.get("/api/inner-map/entries").json() == []


def test_inner_map_encrypted_at_rest(user_client, db):
    from sqlalchemy import text
    user_client.post("/api/inner-map/entries", json={"thoughts": "very private thought"})
    raw = db.execute(text("select thoughts from inner_map_entries")).scalar()
    assert "very private" not in raw


def test_twin_and_matching_never_read_private_data():
    for f in (APP / "modules/twin").rglob("*.py"):
        tree = ast.parse(f.read_text())
        mods = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        mods += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        for m in mods:
            assert not any(x in m for x in ("inner_map", "support_circle", "programmes", "journaling", "safety",
                                            "assessments", "mood_tracking")), (f.name, m)


def test_inner_map_safety_trigger(user_client):
    r = user_client.post("/api/inner-map/entries", json={"thoughts": "I want to kill myself"}).json()
    assert r["safety"]["level"] == "urgent" and r["safety"]["resources"]


# Moment, audio -----------------------------------------------------------------------------------------------

def test_moment_is_public_free_and_complete(client):
    r = client.get("/api/moment").json()
    assert r["question"] == "What would help you most right now?"
    assert [o["key"] for o in r["options"]] == ORDER and len(ORDER) == 7
    assert r["not_safe"]["href"] == "/help"
    for k in ORDER:
        f = client.get(f"/api/moment/{k}").json()
        assert f["steps"][-1]["type"] == "end"
        for s in f["steps"]:
            if s["type"] == "breathing":
                assert s["optional"] and s["alternative"]           # no forced body exercises


def test_difficult_memory_flow_never_asks_about_the_memory():
    words = re.compile(r"(what happened|describe it\b(?!.*don't)|tell me about|write about the memory)", re.I)
    for s in FLOWS["difficult_memory"]["steps"]:
        assert s["type"] != "write"
        for t in [s.get("text") or "", s.get("prompt") or "", *(s.get("steps") or [])]:
            assert not words.search(t) or "don't need" in t, t


def test_moment_check_triggers_safety_without_storing_text(client, db):
    from app.modules.safety.models import SafetyEvent
    register(client)
    r = client.post("/api/moment/check", json={"text": "I can't keep myself safe"}).json()
    assert r["safety"]["level"] == "urgent"
    ev = db.query(SafetyEvent).filter_by(source="moment").one()
    assert ev.level == "urgent" and not hasattr(ev, "text")
    assert client.post("/api/moment/check", json={"text": "busy day"}).json()["safety"] is None


def test_audio_scripts_have_text_and_durations(client):
    lst = client.get("/api/audio").json()
    assert {a["key"] for a in lst} == {"grounding", "morning", "evening", "self_compassion", "mindfulness", "difficult_day", "sleep"}
    for a in SCRIPTS.values():
        assert a["minutes"] >= 1 and all(s["text"] for s in a["segments"]) and a["review"] == "Wellness guide by EUNOIA"
    assert client.get("/api/audio/grounding").json()["segments"]


# Support Circle and plan -------------------------------------------------------------------------------------

def test_support_circle_never_sends(user_client):
    c = user_client
    r = c.post("/api/support-circle", json={"name": "Mina", "relationship": "friend", "phone": "+971 50 000 0000",
                                            "share": ["plan"]}).json()
    data = c.get("/api/support-circle").json()
    assert data["contacts"][0]["name"] == "Mina" and "never contacts anyone" in data["promise"]
    assert "doesn't replace" in data["reminder"]
    from app.main import app
    paths = [getattr(rt, "path", "") for rt in app.routes]
    assert not any(re.search(r"support-circle.*(send|notify|message|sms|email)", p) for p in paths)
    src = (APP / "modules/support_circle/router.py").read_text()
    assert "smtplib" not in src and "twilio" not in src.lower() and "httpx" not in src
    assert c.delete(f"/api/support-circle/{r['id']}").json()["ok"]


def test_support_contacts_are_owner_only(client):
    from tests.conftest import make_client
    register(client, "a@example.com")
    cid = client.post("/api/support-circle", json={"name": "Mum", "relationship": "family"}).json()["id"]
    other = make_client()
    register(other, "b@example.com")
    assert other.put(f"/api/support-circle/{cid}", json={"name": "x", "relationship": "family"}).status_code == 404
    assert other.get("/api/support-circle").json()["contacts"] == []


def test_maintenance_plan_prefill_edit_delete(premium_client):
    c = premium_client
    pid = _start(c)["id"]
    c.post(f"/api/programmes/{pid}/sessions/1/1/complete", json={"answers": {"useful": 3}})
    c.post("/api/support-circle", json={"name": "Omar", "relationship": "partner"})
    plan = c.get("/api/plan").json()
    assert "Noticing self-talk" in plan["suggestions"]["exercises"] and plan["suggestions"]["people"] == ["Omar"]
    assert len(plan["sections"]) == 8 and "without EUNOIA" in plan["independence"]
    saved = c.put("/api/plan", json={"data": {"early_signs": "cancelling plans", "bogus": "x"}}).json()
    assert saved["data"] == {"early_signs": "cancelling plans"}
    assert c.delete("/api/plan").json()["ok"] and c.get("/api/plan").json()["data"] == {}


# Governance --------------------------------------------------------------------------------------------------

def _make_role(db, email, role):
    u = db.query(User).filter_by(email=email).one()
    u.role = role
    db.commit()


def test_governance_withdraw_hides_content_and_approval_needs_clinician(client, db):
    from tests.conftest import make_client
    register(client, "admin@example.com")
    _make_role(db, "admin@example.com", "admin")
    items = client.get("/api/admin/content?kind=session").json()
    assert len(items) == 36 and all(i["status"] == "pending_clinical_review" for i in items)
    assert client.post("/api/admin/content/A.1/review", json={"action": "approve"}).status_code == 403
    assert client.post("/api/admin/content/moment.lonely/review", json={"action": "withdraw", "notes": "revise"}).json()["status"] == "withdrawn"
    assert "lonely" not in [o["key"] for o in client.get("/api/moment").json()["options"]]
    assert client.get("/api/moment/lonely").status_code == 404
    user = make_client()
    register(user, "u@example.com")
    upgrade(user)
    pid = _start(user)["id"]
    client.post("/api/admin/content/A.2/review", json={"action": "withdraw"})
    assert user.get(f"/api/programmes/{pid}/sessions/2/1").status_code == 410
    j = user.get("/api/programmes/current/journey").json()
    assert j["weeks"][1]["sessions"][0]["status"] == "revising"


def test_production_requires_approval_before_start(client, db, monkeypatch):
    register(client, "c@example.com")
    monkeypatch.setattr(get_settings(), "content_require_approval", True)
    r = client.post("/api/programmes", json={"focus": "finding_calm", "length_weeks": 6})
    assert r.status_code == 422 and "clinical review" in r.json()["detail"]
    opts = client.get("/api/programmes/recommendations").json()["options"]
    assert not any(o["available"] for o in opts)
    _make_role(db, "c@example.com", "clinical_admin")
    for cid in ["pathway.finding_calm"] + [f"B.{i}" for i in range(1, 7)]:
        assert client.post(f"/api/admin/content/{cid}/review", json={"action": "approve"}).json()["status"] == "approved"
    assert client.post("/api/programmes", json={"focus": "finding_calm", "length_weeks": 6}).status_code == 201
    s = client.get("/api/evidence/pathways/finding_calm").json()
    assert s["available"] and s["weeks"][0]["review"]["status_label"] == "Clinically reviewed"


def test_version_change_resets_approval(db, monkeypatch):
    from app.modules.evidence import service
    from app.modules.evidence.models import ContentItem
    service.sync(db)
    row = db.get(ContentItem, "audio.sleep")
    row.status = "approved"
    db.commit()
    monkeypatch.setitem(SCRIPTS["sleep"], "version", "1.1")
    service.sync(db)
    assert db.get(ContentItem, "audio.sleep").status == "pending_clinical_review"


def test_evidence_api(user_client):
    t = user_client.get("/api/evidence/techniques/unhooking").json()
    assert t["origin_label"].startswith("Evidence-informed") and t["references"][0]["verification"] == "unverified"
    o = user_client.get("/api/evidence/pathways/understanding_past").json()
    assert len(o["weeks"]) == 6 and o["weeks"][0]["review"]["note"]


# Outcomes, safety, export ------------------------------------------------------------------------------------

def test_outcomes_are_optional_and_never_efficacy(premium_client):
    pid = _start(premium_client, "finding_way_back")["id"]
    o = premium_client.get("/api/programmes/current/outcomes").json()
    assert o["instrument"] == "phq9" and not o["opted_in"] and "isn't evidence" in o["engagement_note"]
    assert [t["key"] for t in o["timepoints"]] == ["baseline", "interim", "completion", "follow_up"]
    premium_client.post(f"/api/programmes/{pid}/adjust", json={"action": "stop"})
    _start(premium_client, "understanding_past")
    assert premium_client.get("/api/programmes/current/outcomes").json()["instrument"] is None


def test_session_answers_trigger_safety_and_pause_suggestion(premium_client):
    c = premium_client
    pid = _start(c)["id"]
    r = c.post(f"/api/programmes/{pid}/sessions/1/1/complete", json={"answers": {"reflect": "I want to end my life"}}).json()
    assert r["safety"]["level"] == "urgent"
    a = c.get("/api/programmes/current/journey").json()["adaptive"]
    assert a["action"] == "suggest_pause" and a["offer_professional"]


def test_crisis_resources_free_and_public(client):
    assert client.get("/api/safety/resources?country=AE").status_code == 200


def test_export_includes_new_private_data(user_client):
    user_client.post("/api/inner-map/entries", json={"thoughts": "x"})
    user_client.put("/api/plan", json={"data": {"skills": "grounding"}})
    data = user_client.get("/api/users/me/export").json()
    assert data["inner_map"]["entries"] and data["plan"] == {"skills": "grounding"} and "support_circle" in data
