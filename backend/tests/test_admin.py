from tests.conftest import make_client


def test_normal_user_cannot_use_admin_api(auth):
    for path in ["/api/admin/stats", "/api/admin/users", "/api/admin/links"]:
        assert auth.get(path).status_code == 403, path


def test_admin_stats_and_users(admin_client):
    make_client("a@example.com")
    r = admin_client.get("/api/admin/stats")
    assert r.status_code == 200 and r.json()["total_users"] == 2
    users = admin_client.get("/api/admin/users").json()
    assert {u["email"] for u in users} == {"admin@example.com", "a@example.com"}
    assert [u["email"] for u in admin_client.get("/api/admin/users?search=a@").json()] == ["a@example.com"]


def test_admin_can_deactivate_user_and_session_dies(admin_client):
    victim = make_client("victim@example.com")
    uid = next(u["id"] for u in admin_client.get("/api/admin/users").json() if u["email"] == "victim@example.com")
    assert victim.get("/api/auth/me").status_code == 200
    assert admin_client.patch(f"/api/admin/users/{uid}", json={"is_active": False}).status_code == 200
    assert victim.get("/api/auth/me").status_code == 401
    r = victim.post("/api/auth/login", json={"email": "victim@example.com", "password": "Password123"})
    assert r.status_code == 401


def test_admin_cannot_change_self(admin_client):
    me = admin_client.get("/api/auth/me").json()
    assert admin_client.patch(f"/api/admin/users/{me['id']}", json={"role": "user"}).status_code == 400


def test_admin_can_disable_and_delete_any_link(admin_client):
    user = make_client("u@example.com")
    link = user.post("/api/links", json={"original_url": "https://example.com"}).json()
    assert admin_client.get("/api/admin/links").json()["total"] == 1
    assert admin_client.patch(f"/api/admin/links/{link['id']}/disable").json()["status"] == "disabled"
    assert user.get("/api/links").json()["items"][0]["status"] == "disabled"
    assert admin_client.delete(f"/api/admin/links/{link['id']}").status_code == 204
    assert admin_client.get("/api/admin/links").json()["total"] == 0


def test_invalid_role_rejected(admin_client):
    make_client("r@example.com")
    uid = next(u["id"] for u in admin_client.get("/api/admin/users").json() if u["email"] == "r@example.com")
    assert admin_client.patch(f"/api/admin/users/{uid}", json={"role": "superuser"}).status_code == 422
