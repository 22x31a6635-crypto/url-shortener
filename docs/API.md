# API reference

Base path `/api`. Authentication uses a cookie named `access_token` that is set by login/register. In Postman, cookies are kept automatically after you log in.
Errors are JSON: `{"detail": "message"}`. Interactive version: `GET /docs`.

## Auth & profile
| Method | Path | Body | Notes |
|---|---|---|---|
| POST | `/api/auth/register` | `{email, password, name?}` | 201, sets cookie. 409 if email exists. Password: 8+ chars, letter + number |
| POST | `/api/auth/login` | `{email, password}` | 200, sets cookie. 401 on bad credentials |
| POST | `/api/auth/logout` | | 204, clears cookie |
| GET | `/api/auth/me` | | Current user |
| PATCH | `/api/users/me` | `{name?, brand_name?, brand_color?}` | `brand_color` like `#4f46e5` |
| POST | `/api/users/me/password` | `{current_password, new_password}` | Logs out other devices |

## Links (login required, own links only)
| Method | Path | Notes |
|---|---|---|
| POST | `/api/links` | `{original_url, custom_alias?, title?, expires_at?}` → 201. 409 alias taken, 422 invalid/unsafe URL |
| GET | `/api/links` | Query: `search`, `status` (all/active/expired/disabled), `sort` (newest/oldest/clicks), `page`, `page_size` |
| GET | `/api/links/expiring?days=7` | Links expiring soon |
| GET | `/api/links/export.csv` | All your links |
| GET | `/api/links/{id}` | |
| PATCH | `/api/links/{id}` | `{title?, original_url?, expires_at? (null clears), is_active?}` |
| DELETE | `/api/links/{id}` | Also deletes its clicks |
| GET | `/api/links/{id}/qr.png` | QR code in your brand color |
| GET | `/api/links/{id}/analytics?days=30` | Totals, daily, monthly, devices, browsers, OS, countries, referrers |
| GET | `/api/links/{id}/clicks.csv` | Click log (no IPs) |
| GET | `/api/analytics/overview` | Dashboard totals, trends, top links |

## Redirect (public)
| Method | Path | Result |
|---|---|---|
| GET | `/{code}` | 302 to destination · 404 unknown · 410 expired or disabled |

## Admin (admin role required)
| Method | Path | Notes |
|---|---|---|
| GET | `/api/admin/stats` | Platform totals |
| GET | `/api/admin/users?search=` | |
| PATCH | `/api/admin/users/{id}` | `{is_active?, role?}` (cannot change yourself) |
| GET | `/api/admin/links?search=&page=` | |
| PATCH | `/api/admin/links/{id}/disable` | |
| DELETE | `/api/admin/links/{id}` | |

## Other
`GET /api/health` → `{"status":"ok"}`. Rate limit exceeded → `429`.

## Try it with curl
```bash
curl -c jar -H 'Content-Type: application/json' -d '{"email":"me@example.com","password":"Password123"}' localhost:8000/api/auth/register
curl -b jar -H 'Content-Type: application/json' -d '{"original_url":"https://example.com","custom_alias":"hello"}' localhost:8000/api/links
curl -i localhost:8000/hello      # 302 Found
```
