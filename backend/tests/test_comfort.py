"""My Comfort List: CRUD, categories, privacy, suggestions from real items only."""
from sqlalchemy import text

from tests.conftest import make_client, register


def test_empty_by_default_never_prefilled(user_client):
    d = user_client.get("/api/comfort").json()
    assert d["items"] == [] and len(d["categories"]) == 6
    assert user_client.get("/api/comfort/suggestion").json()["suggestion"] is None


def test_crud_categories_and_encryption(user_client, db):
    r = user_client.post("/api/comfort/items", json={"category": "places", "title": "Saadiyat beach at sunrise", "description": "Quiet and wide",
                                                     "easy_to_reach": True, "favourite": True})
    assert r.status_code == 201
    iid = r.json()["item"]["id"]
    assert user_client.post("/api/comfort/items", json={"category": "nope", "title": "x"}).status_code == 422
    assert user_client.post("/api/comfort/items", json={"category": "music", "title": "x", "photo": "javascript:alert(1)"}).status_code == 422
    c = user_client.post("/api/comfort/categories", json={"name": "Little rituals"}).json()
    r2 = user_client.post("/api/comfort/items", json={"category": c["key"], "title": "Candle and tea", "easy_to_reach": True})
    assert r2.json()["item"]["easy_to_reach"] is False  # only places carry that flag
    upd = user_client.put(f"/api/comfort/items/{iid}", json={"category": "places", "title": "Saadiyat beach", "notes": "Go early", "easy_to_reach": True}).json()
    assert upd["item"]["title"] == "Saadiyat beach" and upd["item"]["notes"] == "Go early"
    assert user_client.patch(f"/api/comfort/items/{iid}/favourite", json={"favourite": True}).json()["favourite"] is True
    raw = db.execute(text("SELECT title FROM comfort_items")).scalars().all()
    assert all("beach" not in t and "Candle" not in t for t in raw)
    user_client.delete(f"/api/comfort/categories/{c['key'].split(':')[1]}")
    items = user_client.get("/api/comfort").json()["items"]
    assert {i["category"] for i in items} == {"places", "pleasures"}
    assert user_client.delete(f"/api/comfort/items/{iid}").status_code == 200
    assert len(user_client.get("/api/comfort").json()["items"]) == 1


def test_suggestions_use_only_real_nonprivate_items_and_never_people(user_client):
    user_client.post("/api/comfort/items", json={"category": "people", "title": "My sister"})
    user_client.post("/api/comfort/items", json={"category": "entertainment", "title": "Secret film", "private": True})
    user_client.post("/api/comfort/items", json={"category": "places", "title": "Far-away cafe", "easy_to_reach": False})
    assert user_client.get("/api/comfort/suggestion").json()["suggestion"] is None
    user_client.post("/api/comfort/items", json={"category": "entertainment", "title": "Amélie"})
    s = user_client.get("/api/comfort/suggestion").json()["suggestion"]
    assert s["item"]["title"] == "Amélie" and "Amélie" in s["message"] and "comfort favourites" in s["message"]
    assert user_client.get("/api/comfort/suggestion").json()["suggestion"]["item"]["title"] == "Amélie"  # stable for the day


def test_hard_day_avoids_places_and_revisits_are_recorded(user_client):
    p = user_client.post("/api/comfort/items", json={"category": "places", "title": "Corniche walk", "easy_to_reach": True}).json()["item"]
    user_client.post("/api/mood/quick", json={"feeling": "struggling"})
    assert user_client.get("/api/comfort/suggestion").json()["suggestion"] is None
    assert user_client.post(f"/api/comfort/items/{p['id']}/revisited").status_code == 200
    assert user_client.post(f"/api/comfort/items/{p['id']}/revisited").status_code == 200
    assert len(user_client.get("/api/users/me/export").json()["comfort_list"]["revisits"]) == 1


def test_items_are_private_to_their_owner(user_client):
    iid = user_client.post("/api/comfort/items", json={"category": "music", "title": "Our song"}).json()["item"]["id"]
    other = make_client()
    register(other, email="other@example.com")
    assert other.get("/api/comfort").json()["items"] == []
    assert other.put(f"/api/comfort/items/{iid}", json={"category": "music", "title": "hijack"}).status_code == 404
    assert other.delete(f"/api/comfort/items/{iid}").status_code == 404


def test_safety_layer_runs_on_comfort_text(user_client):
    r = user_client.post("/api/comfort/items", json={"category": "reminders", "title": "Reasons", "notes": "I want to end my life"})
    assert r.status_code == 201 and r.json()["safety"]["level"] == "urgent"
