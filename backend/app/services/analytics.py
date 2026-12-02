"""Analytics queries. Written to work on both PostgreSQL and SQLite."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Click, Link


def _since(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def _daily_counts(db: Session, since: datetime, link_ids=None, user_id: int | None = None) -> dict[str, int]:
    day = func.date(Click.clicked_at)
    q = select(day, func.count(Click.id)).where(Click.clicked_at >= since)
    if link_ids is not None:
        q = q.where(Click.link_id.in_(link_ids))
    if user_id is not None:
        q = q.join(Link, Link.id == Click.link_id).where(Link.user_id == user_id)
    q = q.group_by(day)
    return {str(d): c for d, c in db.execute(q).all()}


def _fill_days(counts: dict[str, int], days: int) -> list[dict]:
    today = datetime.now(timezone.utc).date()
    out = []
    for i in range(days - 1, -1, -1):
        d: date = today - timedelta(days=i)
        out.append({"date": d.isoformat(), "clicks": counts.get(d.isoformat(), 0)})
    return out


def _monthly(counts: dict[str, int]) -> list[dict]:
    months: dict[str, int] = defaultdict(int)
    for d, c in counts.items():
        months[d[:7]] += c
    return [{"month": m, "clicks": months[m]} for m in sorted(months)]


def _breakdown(db: Session, column, link_id: int, since: datetime, limit: int = 10) -> list[dict]:
    q = (
        select(column, func.count(Click.id).label("n"))
        .where(Click.link_id == link_id, Click.clicked_at >= since)
        .group_by(column)
        .order_by(func.count(Click.id).desc())
        .limit(limit)
    )
    return [{"name": (name or "Unknown"), "clicks": n} for name, n in db.execute(q).all()]


def link_stats(db: Session, link: Link, days: int = 30) -> dict:
    since = _since(days)
    total = db.scalar(select(func.count(Click.id)).where(Click.link_id == link.id)) or 0
    in_range = db.scalar(
        select(func.count(Click.id)).where(Click.link_id == link.id, Click.clicked_at >= since)
    ) or 0
    unique = db.scalar(
        select(func.count(func.distinct(Click.visitor_hash))).where(
            Click.link_id == link.id, Click.clicked_at >= since
        )
    ) or 0
    daily_counts = _daily_counts(db, since, link_ids=[link.id])
    year_counts = _daily_counts(db, _since(365), link_ids=[link.id])
    return {
        "link_id": link.id,
        "code": link.code,
        "days": days,
        "total_clicks": total,
        "clicks_in_range": in_range,
        "unique_visitors": unique,  # unique per day (hash rotates daily)
        "daily": _fill_days(daily_counts, days),
        "monthly": _monthly(year_counts),
        "devices": _breakdown(db, Click.device, link.id, since),
        "browsers": _breakdown(db, Click.browser, link.id, since),
        "operating_systems": _breakdown(db, Click.os, link.id, since),
        "countries": [c for c in _breakdown(db, Click.country, link.id, since) if c["name"] != "Unknown"],
        "referrers": _breakdown(db, Click.referrer, link.id, since),
    }


def top_links(db: Session, user_id: int | None, limit: int = 5) -> list[dict]:
    q = (
        select(Link.id, Link.code, Link.title, Link.original_url, func.count(Click.id).label("n"))
        .join(Click, Click.link_id == Link.id)
        .group_by(Link.id)
        .order_by(func.count(Click.id).desc())
        .limit(limit)
    )
    if user_id is not None:
        q = q.where(Link.user_id == user_id)
    return [
        {"id": i, "code": code, "title": title, "original_url": url, "clicks": n}
        for i, code, title, url, n in db.execute(q).all()
    ]


def overview(db: Session, user_id: int) -> dict:
    now = datetime.now(timezone.utc)
    total_links = db.scalar(select(func.count(Link.id)).where(Link.user_id == user_id)) or 0
    total_clicks = db.scalar(
        select(func.count(Click.id)).join(Link, Link.id == Click.link_id).where(Link.user_id == user_id)
    ) or 0
    counts_30 = _daily_counts(db, _since(30), user_id=user_id)
    counts_year = _daily_counts(db, _since(365), user_id=user_id)
    clicks_7d = sum(c["clicks"] for c in _fill_days(counts_30, 30)[-7:])
    expiring = db.scalar(
        select(func.count(Link.id)).where(
            Link.user_id == user_id,
            Link.is_active.is_(True),
            Link.expires_at.is_not(None),
            Link.expires_at > now,
            Link.expires_at <= now + timedelta(days=7),
        )
    ) or 0
    return {
        "total_links": total_links,
        "total_clicks": total_clicks,
        "clicks_last_7_days": clicks_7d,
        "expiring_soon": expiring,
        "daily": _fill_days(counts_30, 30),
        "monthly": _monthly(counts_year),
        "top_links": top_links(db, user_id),
    }
