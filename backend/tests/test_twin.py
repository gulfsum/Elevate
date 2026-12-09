"""EUNOIA Twin: eligibility, consent, city filtering, mutual gender preferences, matching, connections, safety."""
from datetime import date

import pytest
from sqlalchemy import text

from app.modules.twin import matching
from tests.conftest import make_client, register

ADULT = "1998-05-01"


def person(email, name, city="abu_dhabi", gender="undisclosed", discover=None, interests=None, **extra):  # noqa: ANN001
    c = make_client()
    register(c, email=email, name=name)
    body = {"consent": True, "birth_date": ADULT, "nickname": name, "city": city, "gender": gender,
            "discover": discover or ["everyone"],
            "interests": interests or {"genres": ["R&B", "Indie"], "artists": ["Frank Ocean"], "hobbies": ["Photography"],
                                       "places": ["Coffee shops", "Beach mornings"], "activities": ["Scenic drives"]}, **extra}
    r = c.post("/api/twin/activate", json=body)
    assert r.status_code == 201, r.text
    return c


def ids(c) -> list[str]:  # noqa: ANN001
    return [p["nickname"] for p in c.get("/api/twin/discover").json()["profiles"]]


def test_flag_off_hides_everything(user_client, monkeypatch):
    from app.core import config
    monkeypatch.setattr(config.get_settings(), "feature_twin", False)
    assert user_client.get("/api/twin").status_code == 404
    assert user_client.get("/api/twin/discover").status_code == 404


def test_explicit_consent_and_adults_only(user_client):
    o = user_client.get("/api/twin").json()
    assert o["status"] == "not_started" and "never used to match you" in o["explainer"]
    base = {"nickname": "Sam", "city": "dubai", "birth_date": ADULT}
    assert user_client.post("/api/twin/activate", json={**base, "consent": False}).status_code == 422
    minor = date.today().replace(year=date.today().year - 17).isoformat()
    assert user_client.post("/api/twin/activate", json={**base, "consent": True, "birth_date": minor}).status_code == 403
    assert user_client.post("/api/twin/activate", json={**base, "consent": True, "city": "atlantis"}).status_code == 422
    assert user_client.post("/api/twin/activate", json={**base, "consent": True, "bio": "text me +971 50 123 4567"}).status_code == 422
    assert user_client.post("/api/twin/activate", json={**base, "consent": True}).status_code == 201
    assert user_client.get("/api/twin").json()["status"] == "active"


def test_same_city_only_and_extra_city_and_no_location_detail():
    a = person("a@x.com", "Aser")
    person("b@x.com", "Maya")
    person("c@x.com", "Lina", city="dubai")
    assert ids(a) == ["Maya"]
    card = a.get("/api/twin/discover").json()["profiles"][0]
    assert card["city"] == "Abu Dhabi"
    for leak in ("lat", "lon", "distance", "address", "coordinates", "birth_date"):
        assert leak not in str(card).lower()
    me = a.get("/api/twin").json()["profile"]
    a.put("/api/twin/profile", json={**{k: me[k] for k in ("nickname", "city", "gender", "discover", "interests", "visibility")}, "extra_city": "dubai"})
    assert set(ids(a)) == {"Maya", "Lina"}


def test_city_detection_returns_only_a_city():
    a = person("a@x.com", "Aser")
    r = a.post("/api/twin/city/detect", json={"lat": 24.47, "lon": 54.37}).json()
    assert r == {"city": "abu_dhabi", "label": "Abu Dhabi"}
    assert a.post("/api/twin/city/detect", json={"lat": 0, "lon": 0}).json()["city"] is None


@pytest.mark.parametrize("a_g,a_d,b_g,b_d,ok", [
    ("man", ["women"], "woman", ["men"], True),
    ("man", ["women"], "woman", ["women"], False),      # B doesn't want men
    ("woman", ["women"], "woman", ["everyone"], True),
    ("man", ["women"], "undisclosed", ["everyone"], False),   # undisclosed only visible to Everyone
    ("undisclosed", ["everyone"], "nonbinary", ["everyone"], True),
    ("nonbinary", ["nonbinary", "women"], "woman", ["nonbinary"], True),
    ("self_describe", ["everyone"], "man", ["men"], False),
])
def test_mutual_gender_preferences(a_g, a_d, b_g, b_d, ok):
    assert matching.mutually_compatible({"gender": a_g, "discover": a_d}, {"gender": b_g, "discover": b_d}) is ok


def test_incompatible_preferences_never_recommended_and_changes_apply_immediately():
    a = person("a@x.com", "Aser", gender="man", discover=["women"])
    b = person("b@x.com", "Maya", gender="woman", discover=["women"])
    assert ids(a) == [] and ids(b) == []
    me = b.get("/api/twin").json()["profile"]
    b.put("/api/twin/profile", json={**{k: me[k] for k in ("nickname", "city", "gender", "interests", "visibility")}, "discover": ["everyone"]})
    assert ids(a) == ["Maya"]
    card = a.get("/api/twin/discover").json()["profiles"][0]
    assert card["gender"] is None    # hidden unless Maya chose to show it


def test_compatibility_is_shared_declared_interests_only():
    s = matching.compatibility({"genres": ["R&B"], "artists": ["Frank Ocean"], "hobbies": ["Photography"]},
                               {"genres": ["r&b", "Jazz"], "artists": ["Frank Ocean"], "hobbies": ["Photography"]})
    assert s.percent == 100 and set(s.shared) == {"r&b", "Frank Ocean", "Photography"}
    assert matching.compatibility({"genres": ["Rock"]}, {"genres": ["Jazz"]}).percent == 0
    assert matching.compatibility({}, {"genres": ["Jazz"]}).percent == 0
    hidden = matching.compatibility({"artists": ["SZA"]}, {"artists": ["SZA"]}, visible={"artists": False})
    assert hidden.shared == [] and hidden.percent == 0
    a = person("a@x.com", "Aser")
    person("b@x.com", "Maya")
    c = a.get("/api/twin/discover").json()["profiles"][0]["compatibility"]
    assert c["label"] == "Shared-interest compatibility" and c["percent"] == 100


def test_hidden_fields_are_not_exposed():
    a = person("a@x.com", "Aser")
    person("b@x.com", "Maya", visibility={"age": False, "city": False, "artists": False, "photo": False})
    card = a.get("/api/twin/discover").json()["profiles"][0]
    assert card["age"] is None and card["city"] is None and "artists" not in card["interests"] and "Frank Ocean" not in card["compatibility"]["shared"]


def test_mutual_connection_required_before_messaging():
    a = person("a@x.com", "Aser")
    b = person("b@x.com", "Maya")
    bid = a.get("/api/twin/discover").json()["profiles"][0]["id"]
    rid = a.post("/api/twin/requests", json={"to_id": bid}).json()["id"]
    assert a.post("/api/twin/requests", json={"to_id": bid}).status_code == 409
    assert a.get("/api/twin/connections").json() == []
    inc = b.get("/api/twin/requests").json()["incoming"]
    assert len(inc) == 1 and inc[0]["from"]["nickname"] == "Aser"
    assert a.post(f"/api/twin/requests/{rid}/accept").status_code == 404   # can't accept your own request
    cid = b.post(f"/api/twin/requests/{rid}/accept").json()["connection_id"]
    assert a.post(f"/api/twin/connections/{cid}/messages", json={"body": "Hi! Love that you like Frank Ocean."}).status_code == 201
    assert a.post(f"/api/twin/connections/{cid}/messages", json={"body": "my number is 050 123 4567"}).status_code == 422
    assert a.post(f"/api/twin/connections/{cid}/messages", json={"body": "find me on insta"}).status_code == 422
    msgs = b.get(f"/api/twin/connections/{cid}/messages").json()
    assert [m["body"] for m in msgs["messages"]] == ["Hi! Love that you like Frank Ocean."] and msgs["safety_tips"]
    stranger = person("s@x.com", "Sara")
    assert stranger.get(f"/api/twin/connections/{cid}/messages").status_code == 404
    assert stranger.post(f"/api/twin/connections/{cid}/messages", json={"body": "hey"}).status_code == 404
    a.delete(f"/api/twin/connections/{cid}")
    assert b.post(f"/api/twin/connections/{cid}/messages", json={"body": "still there?"}).status_code == 403


def test_declined_requests_cannot_be_resent():
    a = person("a@x.com", "Aser")
    b = person("b@x.com", "Maya")
    bid = a.get("/api/twin/discover").json()["profiles"][0]["id"]
    rid = a.post("/api/twin/requests", json={"to_id": bid}).json()["id"]
    b.post(f"/api/twin/requests/{rid}/decline")
    assert a.post("/api/twin/requests", json={"to_id": bid}).status_code in (404, 409)
    assert ids(a) == []


def test_blocking_is_immediate_and_cannot_be_bypassed():
    a = person("a@x.com", "Aser")
    b = person("b@x.com", "Maya")
    aid = b.get("/api/twin/discover").json()["profiles"][0]["id"]
    bid = a.get("/api/twin/discover").json()["profiles"][0]["id"]
    rid = a.post("/api/twin/requests", json={"to_id": bid}).json()["id"]
    cid = b.post(f"/api/twin/requests/{rid}/accept").json()["connection_id"]
    b.post(f"/api/twin/block/{aid}")
    assert a.post(f"/api/twin/connections/{cid}/messages", json={"body": "hello?"}).status_code == 403
    assert ids(a) == [] and ids(b) == []
    assert a.get(f"/api/twin/profiles/{bid}").status_code == 404
    assert a.post("/api/twin/requests", json={"to_id": bid}).status_code == 404
    assert a.get("/api/twin/connections").json() == []


def test_reporting_and_auto_restriction():
    target = person("t@x.com", "Troll")
    tid = None
    for i in range(3):
        r = person(f"r{i}@x.com", f"R{i}")
        tid = tid or next(p["id"] for p in r.get("/api/twin/discover").json()["profiles"] if p["nickname"] == "Troll")
        assert r.post("/api/twin/report", json={"user_id": tid, "reason": "harassment", "details": "rude"}).status_code == 201
    assert target.get("/api/twin").json()["profile"]["restricted"] is True
    assert target.get("/api/twin/discover").json()["profiles"] == []
    fresh = person("f@x.com", "Fresh")
    assert "Troll" not in ids(fresh)
    assert fresh.post("/api/twin/report", json={"user_id": tid, "reason": "made_up"}).status_code == 422


def test_pause_and_delete_remove_from_recommendations_immediately():
    a = person("a@x.com", "Aser")
    b = person("b@x.com", "Maya")
    assert ids(a) == ["Maya"]
    b.post("/api/twin/pause", json={"paused": True})
    assert ids(a) == []
    b.post("/api/twin/pause", json={"paused": False})
    assert ids(a) == ["Maya"]
    bid = a.get("/api/twin/discover").json()["profiles"][0]["id"]
    a.post(f"/api/twin/profiles/{bid}/action", json={"action": "save"})
    b.delete("/api/twin/profile")
    assert ids(a) == [] and a.get("/api/twin/saved").json() == []
    assert b.get("/api/twin").json()["status"] == "not_started"


def test_account_deletion_removes_twin_data(db):
    a = person("a@x.com", "Aser")
    b = person("b@x.com", "Maya")
    bid = a.get("/api/twin/discover").json()["profiles"][0]["id"]
    rid = a.post("/api/twin/requests", json={"to_id": bid}).json()["id"]
    b.post(f"/api/twin/requests/{rid}/accept")
    from tests.conftest import PASSWORD
    assert b.post("/api/users/me/delete", json={"password": PASSWORD, "confirm": "DELETE"}).status_code == 200
    assert db.execute(text("SELECT count(*) FROM twin_profiles")).scalar() == 1
    assert db.execute(text("SELECT count(*) FROM twin_connections")).scalar() == 0
    assert a.get("/api/twin/connections").json() == [] and ids(a) == []


def test_unauthorised_and_cross_user_access(client):
    assert client.get("/api/twin").status_code == 401
    a = person("a@x.com", "Aser")
    other = make_client()
    register(other, email="z@x.com")
    assert other.get("/api/twin/discover").status_code == 409     # no profile, no discovery
    far = person("far@x.com", "Far", city="london")
    assert a.get("/api/twin/discover").json()["profiles"] == []
    near = person("near@x.com", "Near")
    near_id = a.get("/api/twin/discover").json()["profiles"][0]["id"]
    assert near.get("/api/twin").status_code == 200
    assert far.get(f"/api/twin/profiles/{near_id}").status_code == 404   # other city: not viewable by id
    assert far.post("/api/twin/requests", json={"to_id": near_id}).status_code == 404


def test_profile_export(db):
    a = person("a@x.com", "Aser")
    e = a.get("/api/twin/export").json()
    assert e["profile"]["nickname"] == "Aser" and "connections" in e
    assert a.get("/api/users/me/export").json()["twin"]["profile"]["city"] == "abu_dhabi"
