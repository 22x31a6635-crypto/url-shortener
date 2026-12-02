import csv
import io
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.ratelimit import limiter
from app.db.session import get_db
from app.models import Click, Link, User
from app.schemas.link import LinkCreate, LinkOut, LinkPage, LinkUpdate
from app.services import analytics
from app.services.codegen import RESERVED, generate_code
from app.services.links import (
    as_utc,
    click_count,
    get_owned_link,
    short_url,
    to_out,
)
from app.services.qr import make_qr_png
from app.services.url_safety import UnsafeURLError, check_safe_browsing

router = APIRouter(prefix="/api", tags=["links"])


def _csv_safe(value) -> str:
    """Stop CSV/Excel formula injection: cells starting with = + - @ are prefixed with '."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _csv_response(rows: list[list], header: list[str], filename: str) -> StreamingResponse:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    for row in rows:
        writer.writerow([_csv_safe(v) for v in row])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/links", response_model=LinkOut, status_code=201)
@limiter.limit(settings.create_link_rate_limit)
def create_link(
    request: Request,
    data: LinkCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    owned = db.scalar(select(func.count(Link.id)).where(Link.user_id == user.id)) or 0
    if owned >= settings.max_links_per_user:
        raise HTTPException(403, f"Link limit reached ({settings.max_links_per_user})")

    try:
        check_safe_browsing(data.original_url)
    except UnsafeURLError as exc:
        raise HTTPException(422, str(exc))

    if data.custom_alias:
        link = Link(user_id=user.id, code=data.custom_alias, original_url=data.original_url,
                    title=data.title.strip(), expires_at=data.expires_at)
        db.add(link)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "This alias is already taken")
        return to_out(link, 0)

    # Random code: if it collides with an existing one, try again (very rare).
    for _ in range(8):
        code = generate_code()
        if code.lower() in RESERVED:
            continue
        link = Link(user_id=user.id, code=code, original_url=data.original_url,
                    title=data.title.strip(), expires_at=data.expires_at)
        db.add(link)
        try:
            db.commit()
            return to_out(link, 0)
        except IntegrityError:
            db.rollback()
    raise HTTPException(500, "Could not generate a unique code, please try again")


@router.get("/links", response_model=LinkPage)
def list_links(
    search: str = Query(default="", max_length=200),
    status: Literal["all", "active", "expired", "disabled"] = "all",
    sort: Literal["newest", "oldest", "clicks"] = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    counts = (
        select(Click.link_id, func.count(Click.id).label("n")).group_by(Click.link_id).subquery()
    )
    clicks_col = func.coalesce(counts.c.n, 0)
    filters = [Link.user_id == user.id]
    if search.strip():
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escaped}%"
        filters.append(or_(
            Link.code.ilike(like, escape="\\"),
            Link.title.ilike(like, escape="\\"),
            Link.original_url.ilike(like, escape="\\"),
        ))
    if status == "disabled":
        filters.append(Link.is_active.is_(False))
    elif status == "expired":
        filters += [Link.is_active.is_(True), Link.expires_at.is_not(None), Link.expires_at <= now]
    elif status == "active":
        filters += [Link.is_active.is_(True), or_(Link.expires_at.is_(None), Link.expires_at > now)]

    total = db.scalar(select(func.count(Link.id)).where(*filters)) or 0
    order = {"newest": Link.created_at.desc(), "oldest": Link.created_at.asc(), "clicks": clicks_col.desc()}[sort]
    q = (
        select(Link, clicks_col)
        .outerjoin(counts, counts.c.link_id == Link.id)
        .where(*filters)
        .order_by(order, Link.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = [to_out(link, n) for link, n in db.execute(q).all()]
    return LinkPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/links/expiring", response_model=list[LinkOut])
def expiring_links(
    days: int = Query(default=7, ge=1, le=60),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """In-app expiration notifications: active links that expire within N days."""
    now = datetime.now(timezone.utc)
    rows = db.scalars(
        select(Link)
        .where(Link.user_id == user.id, Link.is_active.is_(True), Link.expires_at.is_not(None),
               Link.expires_at > now, Link.expires_at <= now + timedelta(days=days))
        .order_by(Link.expires_at.asc())
    ).all()
    return [to_out(link, click_count(db, link.id)) for link in rows]


@router.get("/links/export.csv")
def export_links(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    counts = select(Click.link_id, func.count(Click.id).label("n")).group_by(Click.link_id).subquery()
    q = (select(Link, func.coalesce(counts.c.n, 0)).outerjoin(counts, counts.c.link_id == Link.id)
         .where(Link.user_id == user.id).order_by(Link.created_at.desc()))
    rows = [
        [link.code, short_url(link.code), link.original_url, link.title, n,
         to_out(link, n).status, as_utc(link.expires_at) or "", as_utc(link.created_at)]
        for link, n in db.execute(q).all()
    ]
    return _csv_response(rows, ["code", "short_url", "original_url", "title", "clicks", "status",
                                "expires_at", "created_at"], "links.csv")


@router.get("/links/{link_id}", response_model=LinkOut)
def get_link(link_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    link = get_owned_link(db, link_id, user)
    return to_out(link, click_count(db, link.id))


@router.patch("/links/{link_id}", response_model=LinkOut)
def update_link(link_id: int, data: LinkUpdate, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    link = get_owned_link(db, link_id, user)
    fields = data.model_fields_set
    if "original_url" in fields and data.original_url is not None:
        try:
            check_safe_browsing(data.original_url)
        except UnsafeURLError as exc:
            raise HTTPException(422, str(exc))
        link.original_url = data.original_url
    if "title" in fields and data.title is not None:
        link.title = data.title.strip()
    if "expires_at" in fields:
        link.expires_at = data.expires_at  # None removes the expiry
    if "is_active" in fields and data.is_active is not None:
        link.is_active = data.is_active
    db.commit()
    return to_out(link, click_count(db, link.id))


@router.delete("/links/{link_id}", status_code=204)
def delete_link(link_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    link = get_owned_link(db, link_id, user)
    db.delete(link)
    db.commit()


@router.get("/links/{link_id}/qr.png")
def link_qr(link_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    link = get_owned_link(db, link_id, user)
    png = make_qr_png(short_url(link.code), user.brand_color)
    return Response(content=png, media_type="image/png", headers={"Cache-Control": "private, max-age=300"})


@router.get("/links/{link_id}/analytics")
def link_analytics(link_id: int, days: int = Query(default=30, ge=1, le=365),
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    link = get_owned_link(db, link_id, user)
    return analytics.link_stats(db, link, days)


@router.get("/links/{link_id}/clicks.csv")
def export_clicks(link_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    link = get_owned_link(db, link_id, user)
    clicks = db.scalars(
        select(Click).where(Click.link_id == link.id).order_by(Click.clicked_at.desc()).limit(50000)
    ).all()
    rows = [[as_utc(c.clicked_at), c.device, c.browser, c.os, c.country, c.referrer] for c in clicks]
    return _csv_response(rows, ["clicked_at", "device", "browser", "os", "country", "referrer"],
                         f"clicks-{link.code}.csv")


@router.get("/analytics/overview")
def analytics_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return analytics.overview(db, user.id)
