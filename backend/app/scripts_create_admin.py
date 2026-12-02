"""Create (or promote) an admin user from the command line.

Usage:  python -m app.scripts_create_admin you@example.com 'StrongPass123'
"""
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: python -m app.scripts_create_admin EMAIL PASSWORD")
    email, password = sys.argv[1].strip().lower(), sys.argv[2]
    if len(password) < 8:
        sys.exit("Password must be at least 8 characters")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user:
            user.role = "admin"
            user.password_hash = hash_password(password)
            user.token_version += 1
            print(f"Updated existing user {email} -> admin")
        else:
            db.add(User(email=email, name="Admin", role="admin", password_hash=hash_password(password)))
            print(f"Created admin {email}")
        db.commit()


if __name__ == "__main__":
    main()
