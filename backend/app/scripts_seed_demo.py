"""Fill the database with demo data (for screenshots and local testing). Never use in production.

Usage:  python -m app.scripts_seed_demo
Creates demo@example.com / DemoPass123 with a few links and about 600 fake clicks over 60 days.
"""
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Click, Link, User

LINKS = [
    ("launch", "Product launch page", "https://example.com/blog/launch-day", 220),
    ("resume", "My resume", "https://example.com/files/resume.pdf", 140),
    ("yt-demo", "YouTube demo video", "https://example.org/watch?v=demo", 95),
    ("docs", "Documentation", "https://example.net/docs/getting-started", 60),
    ("promo-dec", "December promo", "https://example.com/promo?utm_source=short", 40),
]
DEVICES = [("desktop", "Chrome", "Windows"), ("desktop", "Firefox", "Linux"), ("mobile", "Mobile Safari", "iOS"),
           ("mobile", "Chrome Mobile", "Android"), ("desktop", "Safari", "Mac OS X"), ("tablet", "Mobile Safari", "iOS")]
WEIGHTS = [38, 8, 25, 18, 8, 3]
COUNTRIES = ["IN", "US", "GB", "DE", "CA", "SG", ""]
REFERRERS = ["direct", "direct", "twitter.com", "linkedin.com", "news.ycombinator.com", "google.com", "reddit.com"]


def main() -> None:
    if settings.environment == "production":
        raise SystemExit("Refusing to seed demo data in production")
    random.seed(7)
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == "demo@example.com")):
            raise SystemExit("Demo user already exists")
        user = User(email="demo@example.com", name="Demo User", password_hash=hash_password("DemoPass123"),
                    brand_name="Acme Links", brand_color="#4f46e5")
        db.add(user)
        db.flush()
        now = datetime.now(timezone.utc)
        for i, (code, title, url, n) in enumerate(LINKS):
            expires = now + timedelta(days=3) if code == "promo-dec" else None
            link = Link(user_id=user.id, code=code, title=title, original_url=url, expires_at=expires,
                        created_at=now - timedelta(days=60 - i * 3))
            db.add(link)
            db.flush()
            for _ in range(n):
                age_days = int(random.triangular(0, 59, 4))  # more recent clicks than old ones
                when = now - timedelta(days=age_days, minutes=random.randint(0, 1439))
                device, browser, os_name = random.choices(DEVICES, WEIGHTS)[0]
                db.add(Click(link_id=link.id, clicked_at=when, device=device, browser=browser, os=os_name,
                             country=random.choice(COUNTRIES), referrer=random.choice(REFERRERS),
                             visitor_hash=f"{random.randint(0, n // 2 + 5):032x}"))
        db.commit()
        print("Demo data created. Log in with demo@example.com / DemoPass123")


if __name__ == "__main__":
    main()
