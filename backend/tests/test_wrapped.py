"""EUNOIA Wrapped: accurate stats from real records, no fabrication, private sharing, archive."""
from app.modules.wrapped import builder
from app.modules.wrapped.router import SOURCES
from tests.conftest import make_client, register
from tests.monthdata import seed_last_month

ALL = {k: True for k in SOURCES}


def test_off_until_permission(user_client):
    assert user_client.get("/api/wrapped").json()["enabled"] is False
    assert user_client.post("/api/wrapped/generate", json={}).status_code == 403
    assert user_client.put("/api/wrapped/preferences", json={"consent": False, "sources": ALL}).status_code == 422


def test_stats_are_accurate_and_music_is_labelled_honestly(user_client, db):
    s = seed_last_month(user_client, db)
    user_client.put("/api/wrapped/preferences", json={"consent": True, "sources": ALL})
    w = user_client.post("/api/wrapped/generate", json={"month": s["month"]}).json()
    m = w["metrics"]
    assert m["checkin_days"] == 7 and m["top_mood"] == "Good"
    assert sum(x["count"] for x in m["mood_distribution"]) == 7
    assert m["journal_entries"] == 4 and m["activities_completed"] == 3
    assert m["favourite_activity_category"] == "Get outside"
    assert m["themes"] == ["rest"]                      # "tired" appeared 3 times
    assert m["songs_saved"] == 0 and m["listening"] is None and m["identity"] is None   # nothing saved, nothing invented
    keys = [x["key"] for x in w["slides"]]
    assert keys[0] == "intro" and "music" not in keys and "quote" not in keys and keys[-1] == "next"
    assert "You made time for yourself 3 times." in m["little_wins"]
    assert len(m["next_month"]) == 3
    assert "score" not in str(m).lower().replace("not a score", "")
    for sl in w["slides"]:
        assert sl["shareable"] == (sl["key"] not in builder.SENSITIVE)


def test_sources_switched_off_are_absent(user_client, db):
    s = seed_last_month(user_client, db)
    user_client.put("/api/wrapped/preferences", json={"consent": True, "sources": {**{k: False for k in SOURCES}, "activities": True}})
    m = user_client.post("/api/wrapped/generate", json={"month": s["month"]}).json()["metrics"]
    assert "checkin_days" not in m and "journal_entries" not in m and m["activities_completed"] == 3


def test_music_identity_from_saved_songs():
    t = lambda title, genre, moods: {"title": title, "artist": "A", "genre_key": genre, "genre": genre.upper(), "mood_keys": moods}  # noqa: E731
    ident = builder.music_identity([t("a", "rnb", ["quiet_evenings"]), t("b", "rnb", ["quiet_evenings"]), t("c", "pop", ["quiet_evenings"])], [], None)
    assert ident["title"] in ("THE NIGHT DRIVE SOUL", "THE R&B ROMANTIC") and "not a personality test" in ident["note"]
    assert builder.music_identity([], [], None) is None


def test_sharing_is_opt_in_and_sensitive_slides_cannot_be_shared(user_client, db):
    s = seed_last_month(user_client, db)
    user_client.put("/api/wrapped/preferences", json={"consent": True, "sources": ALL})
    user_client.post("/api/wrapped/generate", json={"month": s["month"]})
    mo = s["month"]
    assert user_client.get(f"/api/wrapped/{mo}").json()["shared_slides"] == []
    assert user_client.get(f"/api/wrapped/{mo}/card/checkins").status_code == 403
    assert user_client.put(f"/api/wrapped/{mo}/share", json={"slides": ["moods"]}).status_code == 422
    assert user_client.put(f"/api/wrapped/{mo}/share", json={"slides": ["journal"]}).status_code == 422
    assert user_client.put(f"/api/wrapped/{mo}/share", json={"slides": ["checkins", "wins"]}).status_code == 200
    card = user_client.get(f"/api/wrapped/{mo}/card/checkins").json()
    assert card["headline"] == "7 days" and card["brand"] == "EUNOIA"
    assert "sunset" not in str(card).lower()


def test_archive_replay_save_delete_and_privacy(user_client, db):
    s = seed_last_month(user_client, db)
    user_client.put("/api/wrapped/preferences", json={"consent": True, "sources": ALL})
    assert user_client.get("/api/today").json()["wrapped"]["message"].endswith("Wrapped is here.")
    user_client.post("/api/wrapped/generate", json={})
    assert user_client.post("/api/wrapped/generate", json={"month": "2999-01"}).status_code == 422
    assert user_client.get(f"/api/wrapped/{s['month']}").status_code == 200   # replay
    user_client.post(f"/api/wrapped/{s['month']}/save")
    assert user_client.get("/api/wrapped").json()["archive"][0]["saved"] is True
    assert user_client.get("/api/today").json()["wrapped"] is None
    other = make_client()
    register(other, email="o@example.com")
    assert other.get(f"/api/wrapped/{s['month']}").status_code == 404
    assert user_client.delete(f"/api/wrapped/{s['month']}").status_code == 200
