"""A Letter to Myself: consent first, only approved sources, exclusions, no fabrication, edit/export/delete."""
from app.modules.letters import generator
from tests.conftest import make_client, register
from tests.monthdata import seed_last_month

ALL = {k: True for k in generator.SOURCES}


def _text(letter: dict) -> str:
    return "\n".join(p["text"] for s in letter["sections"] for p in s["paragraphs"])


def test_consent_is_required_first(user_client):
    assert user_client.post("/api/letters/generate", json={}).status_code == 403
    assert user_client.put("/api/letters/permission", json={"consent": False, "sources": ALL}).status_code == 422
    assert user_client.put("/api/letters/permission", json={"consent": True, "sources": {k: False for k in ALL}}).status_code == 422
    assert user_client.put("/api/letters/permission", json={"consent": True, "sources": ALL, "style": "poetic"}).status_code == 200
    assert user_client.get("/api/letters").json()["permission"]["enabled"] is True


def test_letter_uses_only_real_records_and_respects_sources_and_exclusions(user_client, db):
    s = seed_last_month(user_client, db)
    user_client.put("/api/letters/permission", json={"consent": True, "sources": {**ALL, "journal": False}})
    lt = user_client.post("/api/letters/generate", json={"month": s["month"]}).json()
    t = _text(lt)
    assert "sunset tonight" not in t and lt["sources_used"]["journal"] == 0
    assert "checked in on 7 days" in t and "2 days you marked as not great or hard" in t
    assert lt["title"].startswith("Your letter for ") and [x["key"] for x in lt["sections"]][:2] == ["opening", "looking_back"]
    assert {"remember", "looking_ahead", "closing"} <= {x["key"] for x in lt["sections"]}
    kinds = {p["kind"] for x in lt["sections"] for p in x["paragraphs"]}
    assert kinds <= {"observation", "interpretation", "reflection"}
    # now allow journal but exclude one entry
    user_client.put("/api/letters/permission", json={"consent": True, "sources": ALL})
    cands = user_client.get(f"/api/letters/candidates?month={s['month']}").json()["items"]
    private = next(c for c in cands if c["source_type"] == "journal" and c["source_id"] == s["journal_ids"][3])
    user_client.put("/api/letters/exclusions", json={"source_type": "journal", "source_id": private["source_id"], "excluded": True})
    lt2 = user_client.post("/api/letters/generate", json={"month": s["month"]}).json()
    t2 = _text(lt2)
    assert "The sunset tonight was unreal" in t2           # their own words, quoted
    assert "private thing" not in t2                       # excluded entry never used
    assert lt2["sources_used"]["journal"] == 3
    assert "Watch the sunset" in t2                        # a real completed activity


def test_no_fabrication_on_an_empty_month(user_client):
    user_client.put("/api/letters/permission", json={"consent": True, "sources": ALL})
    lt = user_client.post("/api/letters/generate", json={}).json()
    t = _text(lt)
    assert generator.EMPTY_LOOK_BACK in t
    assert not any(k == "little_wins" for k in [x["key"] for x in lt["sections"]])
    assert "goal" not in t.lower().replace("goals", "")


def test_generator_quotes_skip_crisis_text_and_never_claim_recovery():
    d = generator.MonthData(month="2026-11", journal=[{"id": "1", "date": "2026-11-02", "title": None, "kind": "free", "tags": [],
                                                       "excerpt": "I want to end my life"}])
    out = generator.build(d, "motivational")
    t = "\n".join(p["text"] for s in out["sections"] for p in s["paragraphs"]).lower()
    assert "end my life" not in t
    for banned in ("healed", "recovered", "cured", "overcame your trauma"):
        assert banned not in t


def test_edit_archive_export_delete_and_today_flag(user_client, db):
    s = seed_last_month(user_client, db)
    user_client.put("/api/letters/permission", json={"consent": True, "sources": ALL})
    assert user_client.get("/api/today").json()["letter"]["message"].endswith("reflection is ready.")
    lt = user_client.post("/api/letters/generate", json={"month": s["month"]}).json()
    secs = lt["sections"]
    secs[1]["paragraphs"][0]["text"] = "My own words about this month."
    e = user_client.put(f"/api/letters/{s['month']}", json={"sections": secs, "intentions": ["Walk more", "Call Leila"]}).json()
    assert e["edited"] and e["sections"][1]["paragraphs"][0]["kind"] == "yours" and e["intentions"] == ["Walk more", "Call Leila"]
    assert user_client.post("/api/letters/generate", json={"month": s["month"]}).status_code == 409
    exp = user_client.get(f"/api/letters/{s['month']}/export")
    assert exp.status_code == 200 and "My own words" in exp.text and "Call Leila" in exp.text
    assert user_client.get(f"/api/letters/{s['month']}").json()["read"] in (True, False)
    assert user_client.get("/api/today").json()["letter"] is None   # read now
    assert [a["month"] for a in user_client.get("/api/letters").json()["archive"]] == [s["month"]]
    other = make_client()
    register(other, email="o@example.com")
    assert other.get(f"/api/letters/{s['month']}").status_code == 404
    assert user_client.delete(f"/api/letters/{s['month']}").status_code == 200
    assert user_client.get("/api/letters").json()["archive"] == []


def test_revoke_can_delete_everything(user_client, db):
    seed_last_month(user_client, db)
    user_client.put("/api/letters/permission", json={"consent": True, "sources": ALL})
    user_client.post("/api/letters/generate", json={})
    user_client.post("/api/letters/permission/revoke", json={"delete_letters": True})
    o = user_client.get("/api/letters").json()
    assert o["archive"] == [] and o["permission"]["enabled"] is False
    assert user_client.post("/api/letters/generate", json={}).status_code == 403
