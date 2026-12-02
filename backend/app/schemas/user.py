import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


def _check_password(v: str) -> str:
    if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        raise ValueError("Password must contain at least one letter and one number")
    return v


class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(default="", max_length=100)
    password: str = Field(min_length=8, max_length=128)

    _pw = field_validator("password")(_check_password)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    brand_name: str | None = Field(default=None, max_length=60)
    brand_color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    _pw = field_validator("new_password")(_check_password)


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str
    brand_name: str
    brand_color: str
    created_at: datetime

    model_config = {"from_attributes": True}
