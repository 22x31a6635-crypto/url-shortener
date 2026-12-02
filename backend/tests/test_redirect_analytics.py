from datetime import datetime, timedelta, timezone

from app.db.session import SessionLocal
from app.models import Link

CHROME_DESKTOP = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def make(auth, **extra):
    return auth.post("/api/links", json={"original_url": "https://example.com/target", **extra}).json()


def test_redirect_works_and_is_302(auth, client):
    link = make(auth)
    r = client.get(f"/{link['code']}")
    assert r.status_code == 302
    assert r.headers["location"] == "https://example.com/target"
    assert r.headers["cache-control"] == "no-store"


def test_unknown_and_invalid_codes_404(client):
    assert client.get("/doesnotexist").status_code == 404
    assert client.get("/favicon.ico").status_code == 404
    assert client.get("/ab").status_code == 404


def test_expired_link_returns_410(auth, client):
    link = make(auth)
    with SessionLocal() as db:
        row = db.get(Link, link["id"])
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    assert client.get(f"/{link['code']}").status_code == 410
    assert auth.get(f"/api/links/{link['id']}").json()["status"] == "expired"
    assert auth.get("/api/links?status=expired").json()["total"] == 1


def test_disabled_link_returns_410(auth, client):
    link = make(auth)
    auth.patch(f"/api/links/{link['id']}", json={"is_active": False})
    assert client.get(f"/{link['code']}").status_code == 410


def test_clicks_are_tracked_with_privacy(auth, client):
    link = make(auth)
    client.get(f"/{link['code']}", headers={"user-agent": CHROME_DESKTOP, "referer": "https://news.ycombinator.com/item?id=1&secret=abc"})
    client.get(f"/{link['code']}", headers={"user-agent": IPHONE})
    client.get(f"/{link['code']}", headers={"user-agent": IPHONE})

    stats = auth.get(f"/api/links/{link['id']}/analytics?days=7").json()
    assert stats["total_clicks"] == 3
    assert stats["clicks_in_range"] == 3
    devices = {d["name"]: d["clicks"] for d in stats["devices"]}
    assert devices == {"desktop": 1, "mobile": 2}
    assert {b["name"] for b in stats["browsers"]} >= {"Chrome"}
    referrers = {r["name"] for r in stats["referrers"]}
    assert "news.ycombinator.com" in referrers and "direct" in referrers
    assert all("secret" not in r for r in referrers)  # only the host is kept
    assert len(stats["daily"]) == 7 and stats["daily"][-1]["clicks"] == 3
    assert sum(m["clicks"] for m in stats["monthly"]) == 3
    assert stats["unique_visitors"] == 2  # same IP: desktop UA vs iPhone UA

    # list view shows the count too
    assert auth.get("/api/links").json()["items"][0]["clicks"] == 3


def test_country_header_only_trusted_behind_proxy(auth, client, monkeypatch):
    from app.core.config import settings
    link = make(auth)
    client.get(f"/{link['code']}", headers={"cf-ipcountry": "IN"})
    assert auth.get(f"/api/links/{link['id']}/analytics").json()["countries"] == []  # ignored by default

    monkeypatch.setattr(settings, "trust_proxy", True)
    client.get(f"/{link['code']}", headers={"cf-ipcountry": "IN"})
    countries = auth.get(f"/api/links/{link['id']}/analytics").json()["countries"]
    assert countries == [{"name": "IN", "clicks": 1}]


def test_no_raw_ip_is_stored(auth, client):
    from sqlalchemy import select
    from app.models import Click
    link = make(auth)
    client.get(f"/{link['code']}")
    with SessionLocal() as db:
        click = db.scalar(select(Click))
        values = " ".join(str(getattr(click, c.name)) for c in Click.__table__.columns)
        assert "testclient" not in values and "127.0.0.1" not in values


def test_overview_and_top_links(auth, client):
    a, b = make(auth), make(auth)
    for _ in range(3):
        client.get(f"/{a['code']}")
    client.get(f"/{b['code']}")
    ov = auth.get("/api/analytics/overview").json()
    assert ov["total_links"] == 2 and ov["total_clicks"] == 4 and ov["clicks_last_7_days"] == 4
    assert ov["top_links"][0]["code"] == a["code"] and ov["top_links"][0]["clicks"] == 3


def test_clicks_csv_export(auth, client):
    link = make(auth)
    client.get(f"/{link['code']}", headers={"user-agent": CHROME_DESKTOP})
    r = auth.get(f"/api/links/{link['id']}/clicks.csv")
    lines = r.text.strip().splitlines()
    assert lines[0] == "clicked_at,device,browser,os,country,referrer" and len(lines) == 2


def test_deleting_link_deletes_clicks(auth, client):
    from sqlalchemy import func, select
    from app.models import Click
    link = make(auth)
    client.get(f"/{link['code']}")
    auth.delete(f"/api/links/{link['id']}")
    with SessionLocal() as db:
        assert db.scalar(select(func.count(Click.id))) == 0


def test_security_headers_present(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
