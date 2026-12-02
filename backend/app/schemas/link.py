from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator

from app.services.codegen import validate_alias
from app.services.url_safety import UnsafeURLError, validate_destination


def _clean_url(v: str) -> str:
    try:
        return validate_destination(v)
    except UnsafeURLError as exc:
        raise ValueError(str(exc))


def _future(v: datetime | None) -> datetime | None:
    if v is None:
        return None
    if v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    if v <= datetime.now(timezone.utc):
        raise ValueError("Expiry date must be in the future")
    return v


class LinkCreate(BaseModel):
    original_url: str
    custom_alias: str | None = Field(default=None, max_length=32)
    title: str = Field(default="", max_length=120)
    expires_at: datetime | None = None

    _url = field_validator("original_url")(_clean_url)
    _exp = field_validator("expires_at")(_future)

    @field_validator("custom_alias")
    @classmethod
    def check_alias(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        return validate_alias(v)


class LinkUpdate(BaseModel):
    original_url: str | None = None
    title: str | None = Field(default=None, max_length=120)
    expires_at: datetime | None = None  # send null to remove the expiry
    is_active: bool | None = None

    @field_validator("original_url")
    @classmethod
    def check_url(cls, v: str | None) -> str | None:
        return None if v is None else _clean_url(v)

    _exp = field_validator("expires_at")(_future)


class LinkOut(BaseModel):
    id: int
    code: str
    short_url: str
    original_url: str
    title: str
    clicks: int
    is_active: bool
    status: str  # active | expired | disabled
    expires_at: datetime | None
    created_at: datetime


class LinkPage(BaseModel):
    items: list[LinkOut]
    total: int
    page: int
    page_size: int
