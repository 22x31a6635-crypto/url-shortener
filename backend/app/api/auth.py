from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.ratelimit import limiter
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import User
from app.schemas.user import LoginIn, PasswordChange, ProfileUpdate, RegisterIn, UserOut

router = APIRouter(prefix="/api", tags=["auth"])


def _set_cookie(response: Response, user: User) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=create_access_token(user.id, user.token_version),
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,  # JavaScript cannot read it (protects against XSS theft)
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )


@router.post("/auth/register", response_model=UserOut, status_code=201)
@limiter.limit(settings.auth_rate_limit)
def register(request: Request, data: RegisterIn, response: Response, db: Session = Depends(get_db)):
    user = User(email=data.email, name=data.name.strip(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This email is already registered")
    _set_cookie(response, user)
    return user


@router.post("/auth/login", response_model=UserOut)
@limiter.limit(settings.auth_rate_limit)
def login(request: Request, data: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email))
    # Always run one hash check so the response time does not reveal if the email exists.
    ok = verify_password(user.password_hash if user else DUMMY_HASH, data.password)
    if not user or not ok or not user.is_active:
        raise HTTPException(401, "Incorrect email or password")
    _set_cookie(response, user)
    return user


@router.post("/auth/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(settings.cookie_name, path="/")


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/users/me", response_model=UserOut)
def update_profile(data: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for field in data.model_fields_set:
        value = getattr(data, field)
        if value is not None:
            setattr(user, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    return user


@router.post("/users/me/password", status_code=204)
def change_password(
    data: PasswordChange,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(user.password_hash, data.current_password):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    user.token_version += 1  # logs out every other device
    db.commit()
    _set_cookie(response, user)
