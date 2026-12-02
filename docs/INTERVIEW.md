# Resume and interview preparation

## Resume bullets (edit to match what you actually built and deployed)
- Built a full-stack URL shortener (React, FastAPI, PostgreSQL) with auth, custom aliases, link expiry, QR codes and a click-analytics dashboard.
- Designed a relational schema (users, links, clicks) with Alembic migrations and indexed lookups for the redirect path.
- Implemented security controls: Argon2 password hashing, httpOnly cookie sessions with token revocation, per-user authorization, URL validation/blocklist, rate limiting, and CSV formula-injection protection.
- Built privacy-conscious analytics (no raw IPs; daily-rotating visitor hash; country-level geo only).
- Wrote 70 backend tests (run on SQLite and PostgreSQL), 11 frontend tests and a Playwright browser test; set up GitHub Actions CI.

(Add "deployed on Render/Vercel" and the live link only after you have really deployed it.)

## Questions you should be ready for
1. **How are short codes generated?** Random 7 characters from base62 using Python's `secrets` module (about 3.5 trillion combinations). The database has a unique index; on a collision we retry. Random codes cannot be enumerated in order, unlike auto-increment IDs.
2. **Why 302 and not 301?** 301 is cached by browsers, so later clicks would never reach the server (no analytics) and expiring or disabling a link would not work for returning visitors.
3. **How do you keep redirects fast?** The code column is uniquely indexed, and click logging runs in a background task after the response is sent. At larger scale: cache hot codes in Redis and batch-insert clicks.
4. **How do you prevent open-redirect or phishing abuse?** Redirects only go to URLs validated at creation (http/https only, no credentials, no private hosts, blocklist, optional Safe Browsing), creation needs login, and it is rate limited. Admins can disable links. A shortener cannot remove this risk completely.
5. **How is auth done?** Argon2 hash, JWT in an httpOnly SameSite cookie so JavaScript cannot steal it. A `token_version` on the user lets us revoke every token on password change or block.
6. **How do you stop one user reading another's data?** Every query filters by `user_id`; foreign IDs return 404, not 403, so IDs are not leaked. There are tests for this.
7. **How do you protect against SQL injection?** SQLAlchemy parameterized queries; search text is escaped for `LIKE`; a test sends an injection string.
8. **What would you change to scale?** Redis for rate limits and caching, a queue for click events, partition or roll up the `clicks` table, read replicas, CDN in front of redirects.
9. **What is "unique visitors" here?** A hash of secret + date + IP + user-agent, so it is unique per day only. This is a deliberate privacy trade-off.
10. **What are the weaknesses?** In-memory rate limiter, no email verification/password reset, in-app expiry notices only. Know these before an interviewer finds them.
