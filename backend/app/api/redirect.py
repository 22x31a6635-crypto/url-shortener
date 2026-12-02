import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ratelimit import limiter
from app.db import session as db_session
from app.db.session import get_db
from app.models import Click, Link
from app.services.clientinfo import (
    client_ip,
    country_for,
    parse_user_agent,
    referrer_host,
    visitor_hash,
)
from app.services.codegen import ALIAS_RE
from app.services.links import link_status

router = APIRouter(tags=["redirect"])
log = logging.getLogger(__name__)


def record_click(link_id: int, device: str, browser: str, os_name: str, country: str,
                 referrer: str, vhash: str) -> None:
    """Runs after the redirect is sent, so visitors never wait for analytics."""
    db = db_session.SessionLocal()
    try:
        db.add(Click(link_id=link_id, device=device, browser=browser, os=os_name,
                     country=country, referrer=referrer, visitor_hash=vhash))
        db.commit()
    except Exception:
        log.exception("Could not record click")
        db.rollback()
    finally:
        db.close()


@router.get("/{code}", include_in_schema=False)
@limiter.limit(settings.redirect_rate_limit)
def follow(request: Request, code: str, background: BackgroundTasks, db: Session = Depends(get_db)):
    if not ALIAS_RE.match(code):
        raise HTTPException(404, "Short link not found")
    link = db.scalar(select(Link).where(Link.code == code))
    if not link:
        raise HTTPException(404, "Short link not found")
    state = link_status(link)
    if state != "active":
        raise HTTPException(410, "This link has expired" if state == "expired" else "This link is disabled")

    ua_string = request.headers.get("user-agent", "")
    ip = client_ip(request)
    device, browser, os_name = parse_user_agent(ua_string)
    background.add_task(
        record_click, link.id, device, browser, os_name, country_for(request, ip),
        referrer_host(request.headers.get("referer")), visitor_hash(ip, ua_string),
    )
    # 302 (temporary) so browsers do not cache it and every click is counted.
    return RedirectResponse(link.original_url, status_code=302, headers={"Cache-Control": "no-store"})
