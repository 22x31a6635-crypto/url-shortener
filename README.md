# Smart URL Shortener

A full-stack Bitly-style link shortener: create short links and custom aliases, share them with QR codes, and track clicks with a privacy-friendly analytics dashboard.

**Stack:** React · Vite · Tailwind CSS · FastAPI · PostgreSQL · SQLAlchemy 2 · Alembic · Argon2 · Docker

| Dashboard | Link analytics |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Analytics](docs/screenshots/analytics.png) |

| My links | Admin |
|---|---|
| ![Links](docs/screenshots/links.png) | ![Admin](docs/screenshots/admin.png) |

> **Live demo:** _add your deployed URL here after following [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)_

## Features

- Register, log in, log out. Passwords hashed with Argon2; sessions use an httpOnly cookie (JWT).
- Short links with random 7-character base62 codes, or your own **custom alias**.
- **Link expiration**, enable/disable, edit destination, delete.
- **QR codes** (PNG download), colored with your brand color.
- **Click tracking** with daily and monthly trends, unique visitors, devices, browsers, operating systems, countries and referrers.
- **Link management**: search, filter by status, sort, pagination, one-click copy.
- **CSV export** of links and clicks (protected against spreadsheet formula injection).
- **Expiration notifications** (in-app banner for links expiring within 7 days).
- **User profile** with custom branding (brand name and color) and password change.
- **Admin dashboard**: platform stats, block/unblock users, change roles, disable or delete any link.
- **Security**: URL validation, blocklist plus optional Google Safe Browsing check, rate limiting, per-user data isolation, security headers.

### Privacy by design

We never store raw IP addresses or full user-agent strings. Each click stores only: time, device type, browser, OS, country code (if available), and the referrer **host**. "Unique visitors" uses a hash that changes every day, so a person cannot be followed across days. Country comes from a CDN header (Cloudflare/Vercel) or an optional local GeoLite2 file; no external geolocation API is called.

## Architecture

```
Browser (React SPA)
   │  /api/*  (same origin via Vite proxy / nginx / Vercel rewrite → cookie works, no CORS pain)
   ▼
FastAPI ── slowapi rate limiter ── auth dependency (JWT cookie)
   │            │
   │            ├─ services: url_safety, codegen, qr, analytics, clientinfo
   │            └─ GET /{code} → look up → 302 redirect → log click in a background task
   ▼
PostgreSQL  (users ─< links ─< clicks)   migrations: Alembic
```

Why a **302** redirect and not 301? Browsers cache 301s forever, which would hide repeat clicks from analytics and make expiry/disable ineffective.

## Quick start with Docker

```bash
cp .env.example .env
# put a random value in SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up --build
```

- App: http://localhost:3000 · API docs: http://localhost:8000/docs
- Create an admin: `docker compose exec backend python -m app.scripts_create_admin you@example.com 'StrongPass123'`

> The Docker files were written but **not built in the environment this project was authored in** (no Docker daemon there). If `docker compose up --build` fails for you, please open an issue. The non-Docker route below is the one that was run end to end.

## Quick start without Docker

You need Python 3.13, Node 22 and PostgreSQL 16.

```bash
# 1. Database
createdb shortener     # or use any Postgres; set DATABASE_URL accordingly

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # edit DATABASE_URL / SECRET_KEY
alembic upgrade head                                   # create the tables
python -m app.scripts_create_admin you@example.com 'StrongPass123'
uvicorn app.main:app --reload                          # http://localhost:8000/docs

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev                                            # http://localhost:5173
```

Optional demo data for screenshots: `python -m app.scripts_seed_demo` (login `demo@example.com` / `DemoPass123`).

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | local Postgres |
| `SECRET_KEY` | Signs login tokens. **Required, 32+ chars in production** | dev placeholder |
| `ENVIRONMENT` | `production` turns on strict checks | `development` |
| `COOKIE_SECURE` | Send cookie over HTTPS only (must be `true` in production) | `false` |
| `BASE_URL` | Public URL of the API, used to build short links | `http://localhost:8000` |
| `FRONTEND_URL` | Allowed CORS origin | `http://localhost:5173` |
| `TRUST_PROXY` | Trust `X-Forwarded-For` and CDN country headers (set `true` behind a proxy) | `false` |
| `SAFE_BROWSING_API_KEY` | Optional Google Safe Browsing key | empty (check skipped) |
| `BLOCKED_DOMAINS` | Comma-separated extra blocked domains | empty |
| `GEOIP_DB_PATH` | Optional path to a GeoLite2-Country `.mmdb` | empty |

Rate limits (`DEFAULT_RATE_LIMIT`, `AUTH_RATE_LIMIT`, `CREATE_LINK_RATE_LIMIT`, `REDIRECT_RATE_LIMIT`) and `MAX_LINKS_PER_USER` can also be tuned. See `backend/app/core/config.py`.

## Testing

```bash
cd backend && pytest -q                                  # 70 tests, in-memory SQLite
TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost/shortener_test pytest -q   # same tests on PostgreSQL
cd frontend && npm test                                  # 11 tests (Vitest)
# End-to-end in a real browser (needs both servers running + seeded DB, see e2e/test_e2e.py)
pip install playwright pytest && playwright install chromium && pytest e2e -v
```

What the tests cover: registration/login/logout, password hashing, token revocation, rate limiting, URL validation (including `javascript:`, private IPs, credentials in URLs), alias rules, ownership isolation between users, SQL-injection attempts, redirect behavior (302/404/410), click tracking and privacy, analytics math, CSV injection, admin permissions, and a full browser journey.

## API

Interactive docs at `/docs` (Swagger). Summary in [docs/API.md](docs/API.md).

## Security notes

| Concern | What this project does |
|---|---|
| Passwords | Argon2id hashing; never logged or returned; constant-time-ish login for unknown emails |
| Sessions | JWT in an httpOnly, SameSite=Lax cookie; `Secure` in production; password change or account block revokes old tokens |
| Authorization | Every link/analytics query is filtered by owner; other users' IDs return 404; admin routes need the admin role |
| SQL injection | SQLAlchemy parameterized queries only; `LIKE` wildcards escaped |
| Malicious / abusive URLs | Only http(s); blocks credentials, private/local hosts, own domain, blocklist, optional Safe Browsing; admin can disable links |
| Open redirect | Redirect targets come only from the database (validated at creation); no `?url=` redirect parameter; login "return to" path is checked to be same-site |
| Rate limiting | Per-IP limits on login/register, link creation, redirects and the API in general |
| Secrets | Read from environment; `.env` is git-ignored; app refuses to start in production with a weak key |
| Headers | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, HSTS in production |

**Known limitations (honest list):** the rate limiter stores counters in memory, so with several server processes use Redis; expiration notifications are in-app only (no email); registration reveals whether an email exists (a common trade-off); there is no email verification or password-reset flow; Safe Browsing fails open if Google is unreachable.

## Project structure

```
backend/   FastAPI app (app/api, app/models, app/services, app/core), Alembic migrations, tests
frontend/  React app (src/pages, src/components, src/api), Vitest tests
e2e/       Playwright browser test
docs/      API.md, DEPLOYMENT.md, GITHUB.md, INTERVIEW.md, screenshots
```

## License

MIT
