"""Helpers shared by the link routes."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Click, Link, User
from app.schemas.link import LinkOut


def as_utc(dt: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; treat them as UTC."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def link_status(link: Link) -> str:
    if not link.is_active:
        return "disabled"
    exp = as_utc(link.expires_at)
    if exp is not None and exp <= datetime.now(timezone.utc):
        return "expired"
    return "active"


def short_url(code: str) -> str:
    return f"{settings.base_url}/{code}"


def to_out(link: Link, clicks: int) -> LinkOut:
    return LinkOut(
        id=link.id,
        code=link.code,
        short_url=short_url(link.code),
        original_url=link.original_url,
        title=link.title,
        clicks=clicks,
        is_active=link.is_active,
        status=link_status(link),
        expires_at=as_utc(link.expires_at),
        created_at=as_utc(link.created_at),
    )


def click_count(db: Session, link_id: int) -> int:
    return db.scalar(select(func.count(Click.id)).where(Click.link_id == link_id)) or 0


def get_owned_link(db: Session, link_id: int, user: User) -> Link:
    """Return the link only if it belongs to the user. 404 (not 403) hides other users' IDs."""
    link = db.get(Link, link_id)
    if not link or link.user_id != user.id:
        raise HTTPException(404, "Link not found")
    return link
