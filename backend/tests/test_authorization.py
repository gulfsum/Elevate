from tests.conftest import make_client, register


def two_users():
    a, b = make_client(), make_client()
    register(a, "a@example.com", "A")
    register(b, "b@example.com", "B")
    return a, b


def test_users_cannot_access_each_others_data():
    a, b = two_users()
    j = a.post("/api/journal", json={"body": "private thoughts"}).json()["entry"]["id"]
    m = a.post("/api/mood", json={"mood": 5, "stress": 5, "energy": 5, "sleep_quality": 5, "motivation": 5, "anxiety": 5}).json()["entry"]["id"]
    s = a.post("/api/assessments/sessions", json={"instrument_key": "phq9"}).json()["id"]
    c = a.post("/api/companion/conversations").json()["id"]
    assert b.get(f"/api/journal/{j}").status_code == 404
    assert b.put(f"/api/journal/{j}", json={"body": "x"}).status_code == 404
    assert b.delete(f"/api/journal/{j}").status_code == 404
    assert b.delete(f"/api/mood/{m}").status_code == 404
    assert b.get(f"/api/assessments/sessions/{s}").status_code == 404
    assert b.get(f"/api/companion/conversations/{c}").status_code == 404
    assert b.get("/api/journal").json() == []
    assert b.get("/api/mood").json() == []


def test_unauthenticated_blocked(client):
    for path in ("/api/journal", "/api/mood", "/api/progress/overview", "/api/companion/conversations", "/api/users/me"):
        assert client.get(path).status_code == 401


def test_admin_endpoints_require_role(user_client):
    assert user_client.get("/api/admin/users").status_code == 403
    assert user_client.get("/api/admin/metrics/safety").status_code == 403


def test_admin_cannot_read_private_journals(db):
    from app.modules.users.models import User

    a = make_client()
    register(a, "a@example.com")
    j = a.post("/api/journal", json={"body": "very private"}).json()["entry"]["id"]
    admin = make_client()
    register(admin, "admin@example.com")
    u = db.query(User).filter_by(email="admin@example.com").one()
    u.role = "admin"
    db.commit()
    assert admin.get(f"/api/journal/{j}").status_code == 404
    paths = admin.get("/api/openapi.json").json()["paths"]
    assert not any("journal" in p or "conversation" in p for p in paths if p.startswith("/api/admin"))
    users = admin.get("/api/admin/users").json()["users"]
    assert all(set(u) <= {"id", "email", "role", "is_active", "created_at", "last_login_at", "plan", "subscription_status"} for u in users)


def test_safety_resources_public_without_login(client):
    r = client.get("/api/safety/resources?country=AE")
    assert r.status_code == 200 and r.json()["emergency"]
