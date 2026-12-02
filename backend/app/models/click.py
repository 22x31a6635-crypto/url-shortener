from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.user import utcnow


class Click(Base):
    """One visit to a short link. We store no raw IP address and no full user agent."""

    __tablename__ = "clicks"
    __table_args__ = (Index("ix_clicks_link_time", "link_id", "clicked_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    link_id: Mapped[int] = mapped_column(ForeignKey("links.id", ondelete="CASCADE"))
    clicked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    device: Mapped[str] = mapped_column(String(20), default="other")
    browser: Mapped[str] = mapped_column(String(64), default="Unknown")
    os: Mapped[str] = mapped_column(String(64), default="Unknown")
    country: Mapped[str] = mapped_column(String(2), default="")  # ISO code or empty
    referrer: Mapped[str] = mapped_column(String(255), default="direct")  # host only
    visitor_hash: Mapped[str] = mapped_column(String(32), default="")  # daily-rotating hash

    link = relationship("Link", back_populates="clicks")
