# Deployment guide (free services)

> I could not deploy this for you: it needs your accounts. These steps follow each service's documented flow, but free-tier limits and menus change, so check the current docs if something differs. Nothing here has been run on a live host yet.

**Plan:** PostgreSQL + API on **Render**, frontend on **Vercel**. The frontend proxies `/api/*` to the API (Vercel rewrite), so the browser sees one site and the login cookie works.

## 1. Push to GitHub first
See [GITHUB.md](GITHUB.md).

## 2. Deploy the API + database on Render
1. Create a Render account → **New → Blueprint** → pick your repo. Render reads `render.yaml` and creates the Postgres database and the API service (Docker).
2. When asked, set the `sync: false` variables:
   - `BASE_URL` = the API URL Render gives you, e.g. `https://shortener-api.onrender.com` (you can edit it after the first deploy).
   - `FRONTEND_URL` = your Vercel URL (set after step 3; edit and redeploy).
   - `SAFE_BROWSING_API_KEY` = optional (see below).
3. Wait for the deploy. Open `https://<your-api>/api/health` → should show `{"status":"ok"}`. Migrations run automatically on start.
4. Create your admin account from the Render **Shell** tab: `python -m app.scripts_create_admin you@example.com 'StrongPass123'`.

Free web services on Render sleep after inactivity, so the first request can be slow. Free databases have time limits; for a longer-lived free database use **Neon** instead: create a project, copy its connection string into `DATABASE_URL` (the app accepts `postgresql://` or `postgres://` and converts it).

## 3. Deploy the frontend on Vercel
1. Edit `frontend/vercel.json`: replace `YOUR-API.onrender.com` with your real API host. Commit and push.
2. Vercel → **Add New Project** → import the repo → set **Root Directory** to `frontend`. Framework preset: Vite. Deploy.
3. Copy the Vercel URL into Render's `FRONTEND_URL`, redeploy the API.

## 4. Check it works (do this yourself)
- Register, create a link, open the short link in a private window → it should redirect.
- Check the click appears in analytics.
- Confirm the address bar shows `https://` and the cookie is `Secure`.

## Short link domain
Short links use `BASE_URL`, i.e. the API host (`https://<api>/<code>`). For a shorter domain, add a custom domain to the Render service and set `BASE_URL` to it.

## Optional extras
- **Safe Browsing:** enable the "Safe Browsing API" in Google Cloud, create an API key, and set `SAFE_BROWSING_API_KEY`. Without it, only the built-in checks and blocklist apply.
- **Country analytics:** Vercel/Cloudflare country headers are used automatically when `TRUST_PROXY=true`. Behind the Vercel rewrite the header may not be forwarded, so countries can be empty. Alternatively download a free GeoLite2-Country database (MaxMind account needed) and set `GEOIP_DB_PATH`.
- **Several API workers:** switch the rate limiter storage to Redis (`slowapi` supports `storage_uri`).
