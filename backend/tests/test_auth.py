from tests.conftest import PASSWORD, make_client, register


def test_register_login_me_logout(client):
    register(client, onboard=False)
    assert client.get("/api/auth/me").json()["email"] == "user@example.com"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
    r = client.post("/api/auth/login", json={"email": "USER@example.com", "password": PASSWORD})
    assert r.status_code == 200 and r.json()["onboarding_completed"] is False


def test_wrong_password_and_unknown_email_same_response(client):
    register(client, onboard=False)
    c = make_client()
    a = c.post("/api/auth/login", json={"email": "user@example.com", "password": "Wrong-password-1"})
    b = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong-password-1"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_password_policy(client):
    r = client.post("/api/auth/register", json={"email": "a@example.com", "password": "alllowercase", "display_name": "A",
                                                "accept_terms": True, "accept_sensitive_data": True})
    assert r.status_code == 422


def test_consent_required(client):
    r = client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD, "display_name": "A",
                                                "accept_terms": True, "accept_sensitive_data": False})
    assert r.status_code == 422


def test_password_hash_is_argon2(client, db):
    from app.modules.users.models import User

    register(client, onboard=False)
    u = db.query(User).first()
    assert u.password_hash.startswith("$argon2id$") and PASSWORD not in u.password_hash


def test_csrf_header_required_for_cookie_sessions(client):
    register(client, onboard=False)
    client.headers.pop("x-elevate-csrf")
    assert client.post("/api/mood", json={}).status_code == 403


def test_refresh_rotation_and_reuse_detection(client):
    register(client, onboard=False)
    old = client.cookies.get("elevate_refresh")
    assert client.post("/api/auth/refresh").status_code == 200
    # Replaying the old (rotated) refresh token revokes the whole session family.
    attacker = make_client()
    r = attacker.post("/api/auth/refresh", json={"refresh_token": old})
    assert r.status_code == 401
    client.cookies.delete("elevate_access")
    assert client.post("/api/auth/refresh").status_code == 401


def test_mobile_token_mode():
    c = make_client()
    c.headers["x-elevate-client"] = "mobile"
    r = c.post("/api/auth/register", json={"email": "m@example.com", "password": PASSWORD, "display_name": "M",
                                           "accept_terms": True, "accept_sensitive_data": True})
    body = r.json()
    assert body["access_token"] and body["refresh_token"] and "elevate_access" not in r.cookies
    bare = make_client()
    bare.headers.pop("x-elevate-csrf")
    me = bare.get("/api/auth/me", headers={"authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    r2 = bare.post("/api/auth/refresh", json={"refresh_token": body["refresh_token"]}, headers={"x-elevate-client": "mobile"})
    assert r2.status_code == 200 and r2.json()["refresh_token"] != body["refresh_token"]


def test_login_rate_limited(client):
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "x@example.com", "password": "Wrong-password-1"})
    assert client.post("/api/auth/login", json={"email": "x@example.com", "password": "Wrong-password-1"}).status_code == 429
