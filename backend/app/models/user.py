from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")  # "user" | "admin"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    token_version: Mapped[int] = mapped_column(Integer, default=0)  # bump to log out everywhere
    brand_name: Mapped[str] = mapped_column(String(60), default="")
    brand_color: Mapped[str] = mapped_column(String(7), default="#4f46e5")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    links = relationship("Link", back_populates="owner", cascade="all, delete-orphan", passive_deletes=True)
