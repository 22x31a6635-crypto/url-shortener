from sqlalchemy import select

from app.core.ratelimit import limiter
from app.db.session import SessionLocal
from app.models import User
from tests.conftest import make_client


def test_register_login_logout(client):
    r = client.post("/api/auth/register", json={"email": "A@Example.com", "password": "Password123"})
    assert r.status_code == 201
    assert r.json()["email"] == "a@example.com"  # lower-cased
    assert "password" not in r.text
    assert client.get("/api/auth/me").status_code == 200

    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401

    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "Password123"})
    assert r.status_code == 200
    assert client.get("/api/auth/me").json()["email"] == "a@example.com"


def test_password_is_hashed(client):
    client.post("/api/auth/register", json={"email": "h@example.com", "password": "Password123"})
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "h@example.com"))
        assert user.password_hash != "Password123"
        assert user.password_hash.startswith("$argon2")


def test_duplicate_email_rejected(client):
    body = {"email": "d@example.com", "password": "Password123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_weak_passwords_rejected(client):
    for pw in ["short1", "onlyletters", "12345678"]:
        r = client.post("/api/auth/register", json={"email": "w@example.com", "password": pw})
        assert r.status_code == 422, pw


def test_wrong_password_and_unknown_user_same_error(client):
    client.post("/api/auth/register", json={"email": "x@example.com", "password": "Password123"})
    client.post("/api/auth/logout")
    r1 = client.post("/api/auth/login", json={"email": "x@example.com", "password": "Wrong12345"})
    r2 = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong12345"})
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json()


def test_protected_routes_need_login(client):
    for path in ["/api/links", "/api/analytics/overview", "/api/auth/me", "/api/admin/stats"]:
        assert client.get(path).status_code == 401, path


def test_cookie_is_httponly(client):
    r = client.post("/api/auth/register", json={"email": "c@example.com", "password": "Password123"})
    assert "httponly" in r.headers["set-cookie"].lower()


def test_forged_token_rejected(client):
    client.cookies.set("access_token", "not.a.token")
    assert client.get("/api/auth/me").status_code == 401


def test_profile_and_branding(auth):
    r = auth.patch("/api/users/me", json={"name": "New Name", "brand_name": "Acme", "brand_color": "#ff0000"})
    assert r.status_code == 200
    assert r.json()["brand_color"] == "#ff0000"
    assert auth.patch("/api/users/me", json={"brand_color": "red"}).status_code == 422


def test_change_password_logs_out_other_sessions(auth):
    other = make_client("other@example.com")  # separate user, just to make sure it is unaffected
    second_session = auth.__class__(auth.app, follow_redirects=False)
    second_session.post("/api/auth/login", json={"email": "user@example.com", "password": "Password123"})
    assert second_session.get("/api/auth/me").status_code == 200

    r = auth.post("/api/users/me/password",
                  json={"current_password": "Password123", "new_password": "NewPassword456"})
    assert r.status_code == 204
    assert auth.get("/api/auth/me").status_code == 200  # current session stays valid
    assert second_session.get("/api/auth/me").status_code == 401  # old session revoked
    assert other.get("/api/auth/me").status_code == 200


def test_change_password_needs_correct_current(auth):
    r = auth.post("/api/users/me/password",
                  json={"current_password": "Wrong12345", "new_password": "NewPassword456"})
    assert r.status_code == 400


def test_login_rate_limit(client):
    limiter.enabled = True
    limiter.reset()
    codes = [client.post("/api/auth/login", json={"email": "r@example.com", "password": "Wrong12345"}).status_code
             for _ in range(12)]
    assert 429 in codes
