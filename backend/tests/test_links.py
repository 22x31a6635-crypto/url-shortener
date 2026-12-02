from datetime import datetime, timedelta, timezone

import pytest

from app.services.codegen import generate_code, validate_alias
from app.services.url_safety import UnsafeURLError, validate_destination
from tests.conftest import make_client


def create(client, url="https://example.com/page", **extra):
    return client.post("/api/links", json={"original_url": url, **extra})


# ---------- URL validation ----------
@pytest.mark.parametrize("bad", [
    "javascript:alert(1)", "ftp://example.com", "data:text/html,hi", "file:///etc/passwd",
    "http://localhost/admin", "http://127.0.0.1/", "http://192.168.1.5/", "http://10.0.0.1/",
    "http://[::1]/", "http://intranet/", "https://user:pass@example.com/", "not a url",
    "https://example.com/with space", "http://", "//example.com", "https://printer.local/",
    "https://malware.testing.google.test/x", "http://testserver/abc",
])
def test_bad_urls_rejected(bad):
    with pytest.raises(UnsafeURLError):
        validate_destination(bad)


@pytest.mark.parametrize("good", ["https://example.com", "http://example.com/a?b=1#c", "https://sub.example.co.uk:8080/x"])
def test_good_urls_accepted(good):
    assert validate_destination(good) == good


def test_url_too_long():
    with pytest.raises(UnsafeURLError):
        validate_destination("https://example.com/" + "a" * 3000)


# ---------- code generation ----------
def test_generated_codes_look_right():
    codes = {generate_code() for _ in range(2000)}
    assert len(codes) == 2000  # no duplicates in a small sample
    assert all(len(c) == 7 and c.isalnum() for c in codes)


@pytest.mark.parametrize("alias", ["ab", "has space", "bad!", "api", "Docs", "x" * 33])
def test_bad_aliases(alias):
    with pytest.raises(ValueError):
        validate_alias(alias)


# ---------- create / list / update / delete ----------
def test_create_link(auth):
    r = create(auth, title="  My page ")
    assert r.status_code == 201
    body = r.json()
    assert len(body["code"]) == 7
    assert body["short_url"] == f"http://testserver/{body['code']}"
    assert body["title"] == "My page"
    assert body["status"] == "active"


def test_create_requires_login(client):
    assert create(client).status_code == 401


def test_invalid_url_gives_422(auth):
    r = create(auth, url="javascript:alert(1)")
    assert r.status_code == 422


def test_custom_alias_and_conflict(auth):
    assert create(auth, custom_alias="my-link").json()["code"] == "my-link"
    assert create(auth, custom_alias="my-link").status_code == 409
    assert create(auth, custom_alias="api").status_code == 422
    assert create(auth, custom_alias="a b").status_code == 422


def test_expiry_must_be_future(auth):
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    assert create(auth, expires_at=past).status_code == 422
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert create(auth, expires_at=future).status_code == 201


def test_list_search_filter_sort_pagination(auth):
    for i in range(12):
        create(auth, url=f"https://example.com/item{i}", title=f"Item {i}")
    create(auth, url="https://other.org/zzz", title="Special", custom_alias="special")

    page1 = auth.get("/api/links?page_size=5").json()
    assert page1["total"] == 13 and len(page1["items"]) == 5

    found = auth.get("/api/links?search=special").json()
    assert found["total"] == 1 and found["items"][0]["code"] == "special"
    assert auth.get("/api/links?search=other.org").json()["total"] == 1
    assert auth.get("/api/links?search=%25").json()["total"] == 0  # % is treated literally

    link_id = found["items"][0]["id"]
    auth.patch(f"/api/links/{link_id}", json={"is_active": False})
    assert auth.get("/api/links?status=disabled").json()["total"] == 1
    assert auth.get("/api/links?status=active").json()["total"] == 12


def test_update_and_delete(auth):
    link = create(auth).json()
    r = auth.patch(f"/api/links/{link['id']}", json={"title": "Renamed", "original_url": "https://new.example.org"})
    assert r.status_code == 200 and r.json()["title"] == "Renamed"
    assert auth.patch(f"/api/links/{link['id']}", json={"original_url": "javascript:x"}).status_code == 422

    future = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    assert auth.patch(f"/api/links/{link['id']}", json={"expires_at": future}).json()["expires_at"] is not None
    assert auth.patch(f"/api/links/{link['id']}", json={"expires_at": None}).json()["expires_at"] is None

    assert auth.delete(f"/api/links/{link['id']}").status_code == 204
    assert auth.get(f"/api/links/{link['id']}").status_code == 404


def test_users_cannot_touch_each_others_links(auth):
    link = create(auth).json()
    other = make_client("other@example.com")
    lid = link["id"]
    assert other.get(f"/api/links/{lid}").status_code == 404
    assert other.patch(f"/api/links/{lid}", json={"title": "hack"}).status_code == 404
    assert other.delete(f"/api/links/{lid}").status_code == 404
    assert other.get(f"/api/links/{lid}/analytics").status_code == 404
    assert other.get(f"/api/links/{lid}/qr.png").status_code == 404
    assert other.get(f"/api/links/{lid}/clicks.csv").status_code == 404
    assert other.get("/api/links").json()["total"] == 0


def test_sql_injection_is_harmless(auth):
    create(auth)
    r = auth.get("/api/links", params={"search": "' OR 1=1; DROP TABLE links; --"})
    assert r.status_code == 200 and r.json()["total"] == 0
    assert auth.get("/api/links").json()["total"] == 1


def test_qr_code(auth):
    link = create(auth).json()
    r = auth.get(f"/api/links/{link['id']}/qr.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_expiring_notifications(auth):
    soon = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    later = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    create(auth, custom_alias="soon-link", expires_at=soon)
    create(auth, custom_alias="later-link", expires_at=later)
    create(auth, custom_alias="never-link")
    items = auth.get("/api/links/expiring?days=7").json()
    assert [i["code"] for i in items] == ["soon-link"]
    assert auth.get("/api/analytics/overview").json()["expiring_soon"] == 1


def test_csv_export_blocks_formula_injection(auth):
    create(auth, title="=HYPERLINK(\"http://evil\")")
    r = auth.get("/api/links/export.csv")
    assert r.status_code == 200 and "text/csv" in r.headers["content-type"]
    assert "'=HYPERLINK" in r.text
