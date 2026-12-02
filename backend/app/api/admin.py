from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_admin
from app.db.session import get_db
from app.models import Click, Link, User
from app.schemas.link import LinkOut, LinkPage
from app.services import analytics
from app.services.links import to_out

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


class AdminUserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str
    is_active: bool
    created_at: datetime
    link_count: int


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    role: str | None = None


def _user_out(db: Session, u: User) -> AdminUserOut:
    n = db.scalar(select(func.count(Link.id)).where(Link.user_id == u.id)) or 0
    return AdminUserOut(id=u.id, email=u.email, name=u.name, role=u.role, is_active=u.is_active,
                        created_at=u.created_at, link_count=n)


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=7)
    return {
        "total_users": db.scalar(select(func.count(User.id))) or 0,
        "total_links": db.scalar(select(func.count(Link.id))) or 0,
        "total_clicks": db.scalar(select(func.count(Click.id))) or 0,
        "clicks_last_7_days": db.scalar(select(func.count(Click.id)).where(Click.clicked_at >= since)) or 0,
        "disabled_links": db.scalar(select(func.count(Link.id)).where(Link.is_active.is_(False))) or 0,
        "top_links": analytics.top_links(db, None, 5),
    }


@router.get("/users", response_model=list[AdminUserOut])
def list_users(search: str = Query(default="", max_length=100), db: Session = Depends(get_db)):
    q = select(User).order_by(User.created_at.desc()).limit(500)
    if search.strip():
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        q = q.where(User.email.ilike(f"%{escaped}%", escape="\\"))
    return [_user_out(db, u) for u in db.scalars(q).all()]


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: int, data: AdminUserUpdate, admin: User = Depends(require_admin),
                db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == admin.id:
        raise HTTPException(400, "You cannot change your own role or status")
    if data.role is not None:
        if data.role not in ("user", "admin"):
            raise HTTPException(422, "Role must be 'user' or 'admin'")
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
        if not data.is_active:
            user.token_version += 1  # kicks them out immediately
    db.commit()
    return _user_out(db, user)


@router.get("/links", response_model=LinkPage)
def all_links(search: str = Query(default="", max_length=200), page: int = Query(default=1, ge=1),
              page_size: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    counts = select(Click.link_id, func.count(Click.id).label("n")).group_by(Click.link_id).subquery()
    clicks_col = func.coalesce(counts.c.n, 0)
    filters = []
    if search.strip():
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escaped}%"
        filters.append(Link.code.ilike(like, escape="\\") | Link.original_url.ilike(like, escape="\\"))
    total = db.scalar(select(func.count(Link.id)).where(*filters)) or 0
    q = (select(Link, clicks_col).outerjoin(counts, counts.c.link_id == Link.id).where(*filters)
         .order_by(Link.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    items: list[LinkOut] = [to_out(link, n) for link, n in db.execute(q).all()]
    return LinkPage(items=items, total=total, page=page, page_size=page_size)


@router.patch("/links/{link_id}/disable", response_model=LinkOut)
def disable_link(link_id: int, db: Session = Depends(get_db)):
    """Take down an abusive link."""
    link = db.get(Link, link_id)
    if not link:
        raise HTTPException(404, "Link not found")
    link.is_active = False
    db.commit()
    return to_out(link, 0)


@router.delete("/links/{link_id}", status_code=204)
def delete_any_link(link_id: int, db: Session = Depends(get_db)):
    link = db.get(Link, link_id)
    if not link:
        raise HTTPException(404, "Link not found")
    db.delete(link)
    db.commit()
