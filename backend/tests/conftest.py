import os

# Must be set BEFORE the app is imported: tests use an in-memory SQLite database.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "sqlite://")
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["BASE_URL"] = "http://testserver"
os.environ["ENVIRONMENT"] = "development"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.ratelimit import limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.enabled = False
    limiter.reset()
    yield


@pytest.fixture
def client():
    with TestClient(app, follow_redirects=False) as c:
        yield c


def make_client(email="user@example.com", password="Password123"):
    c = TestClient(app, follow_redirects=False)
    r = c.post("/api/auth/register", json={"email": email, "password": password, "name": "Test"})
    assert r.status_code == 201, r.text
    return c


@pytest.fixture
def auth(client):
    r = client.post("/api/auth/register", json={"email": "user@example.com", "password": "Password123", "name": "T"})
    assert r.status_code == 201
    return client


@pytest.fixture
def admin_client():
    with SessionLocal() as db:
        db.add(User(email="admin@example.com", name="Admin", role="admin",
                    password_hash=hash_password("AdminPass123")))
        db.commit()
    c = TestClient(app, follow_redirects=False)
    r = c.post("/api/auth/login", json={"email": "admin@example.com", "password": "AdminPass123"})
    assert r.status_code == 200
    return c
