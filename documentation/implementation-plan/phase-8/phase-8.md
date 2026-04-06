## Phase 8 — Hardening and operations (EC2 deployment-ready)

This phase turns the backend into something you can run safely in production on **EC2**, with:

- **Gunicorn** (systemd-managed) serving Django
- **WhiteNoise** for static files (`collectstatic` on release)
- **nginx** for TLS termination and reverse proxying to Gunicorn
- **RDS PostgreSQL** as the database
- **S3/CloudFront** hosting the SPA (separate origin from the API)

This plan assumes the Phase 0–7 deliverables exist and tests are green.

---

## Goals

- **Operational correctness**: predictable release steps (migrate + collectstatic), safe env-driven settings, and health checks.
- **Security**: HTTPS everywhere, secure cookie settings, correct CORS/CSRF for a CloudFront-hosted SPA.
- **Maintainability**: logging that works with `journalctl`, minimal configuration drift, repeatable deployment.

---

## Key decisions (record in this doc as they are finalized)

- **API origin vs SPA origin**: SPA is hosted on CloudFront; API is on EC2 behind nginx.
  - If API is on a different site/origin (typical): refresh cookie likely needs **`SameSite=None` + `Secure`**.
- **Static files**: served by **WhiteNoise** (and optionally also by nginx from `STATIC_ROOT` if desired).
- **Process model**: systemd runs Gunicorn; nginx proxies to it.

---

## Deliverables

### 1) Production settings and environment variables

Add/confirm production-ready settings in `backend/config/settings.py` (or a dedicated `settings_prod.py` if you prefer split settings).

- **Required env vars**:
  - `DEBUG=false`
  - `SECRET_KEY` (must not default in production)
  - `ALLOWED_HOSTS` (domain(s) used for the API)
  - `DATABASE_URL` (RDS)
  - `CORS_ALLOWED_ORIGINS` (CloudFront origin)
  - `CSRF_TRUSTED_ORIGINS` (CloudFront origin)
  - Refresh-cookie configuration (see `AGENTS.md`): `REFRESH_COOKIE_SECURE=true` and a production `SameSite` choice

- **Proxy / HTTPS-related settings**:
  - `SECURE_PROXY_SSL_HEADER`
  - `SECURE_SSL_REDIRECT=true` (since nginx terminates TLS)

**Acceptance criteria**
- App refuses to boot in production when `SECRET_KEY` is missing/invalid.
- CORS and CSRF allow the SPA origin.
- Cookie settings are correct for the browser environment (see verification below).

---

### 2) WhiteNoise static files

Configure Django static files to be served via **WhiteNoise**.

- Add WhiteNoise middleware early enough in `MIDDLEWARE`.
- Set `STATIC_URL` and `STATIC_ROOT`.
- Use a WhiteNoise storage suitable for immutable caching (e.g. manifest + compression).
- Ensure `collectstatic --noinput` runs during release.

**Acceptance criteria**
- `collectstatic` runs cleanly in a production-like environment.
- Static assets are served with long cache headers for hashed filenames.

---

### 3) Gunicorn as the app server

Add Gunicorn and document the exact run command and worker settings.

- Decide on:
  - Bind address/port (e.g. `127.0.0.1:8000`)
  - Number of workers (start conservative; scale after measuring)
  - Timeouts

**Acceptance criteria**
- A `gunicorn config.wsgi:application` command can serve the API locally in “prod-ish” mode.

---

### 4) systemd unit file (backend service)

Create a template unit file to run the backend with proper restarts and an env file.

Minimum requirements:
- `WorkingDirectory` points at the backend project root
- `EnvironmentFile` points at a secure file owned by root
- `ExecStart` runs Gunicorn
- `Restart=always` (or similar), with sensible delays

**Acceptance criteria**
- `systemctl start euonymous-backend` starts the API.
- `journalctl -u euonymous-backend` shows logs.

---

### 5) nginx reverse proxy + TLS

Document an nginx config that:
- redirects HTTP → HTTPS
- terminates TLS
- proxies requests to Gunicorn
- forwards proxy headers needed by Django

Important:
- include `X-Forwarded-Proto` so Django can infer HTTPS behind the proxy
- set timeouts appropriate for your endpoints (menus apply/imports can be heavier than simple GETs)

**Acceptance criteria**
- `curl https://api.example.com/health/` returns `{"status": "ok"}`.
- Requests from the CloudFront-hosted SPA succeed with cookies as expected.

---

### 6) Release procedure (migrations + static)

Write down and standardize a repeatable release procedure:

- `python manage.py migrate`
- `python manage.py collectstatic --noinput`
- restart systemd service

Also document rollback expectations:
- roll back by deploying previous code; DB migrations are typically forward-only unless explicitly reversible.

**Acceptance criteria**
- A fresh deploy to a new database works end-to-end.

---

### 7) Observability and rate limiting (minimum viable ops)

- **Logging**:
  - ensure application logs are visible in journald
  - add basic request logging (method/path/status/duration) if not already present
- **Error monitoring** (optional but recommended):
  - Sentry integration for backend exceptions
- **Abuse controls**:
  - rate limit login and invitation endpoints (nginx, Django middleware, or external service)

**Acceptance criteria**
- An auth brute-force attempt is rate-limited (document expected behavior).
- Errors are discoverable without SSHing into code (logs and/or Sentry).

---

## Verification checklist (run before calling Phase 8 “done”)

### Backend
- [ ] `pytest` passes
- [ ] `ruff check .` and `ruff format --check .` pass
- [ ] `manage.py check --deploy` passes (with production env vars set)
- [ ] `gunicorn` boots the app with `DEBUG=false`
- [ ] `collectstatic` completes

### Browser (production origins)
- [ ] Login sets refresh cookie successfully
- [ ] Refresh flow works from the SPA origin (cookie sent/accepted)
- [ ] Logout clears cookie
- [ ] CORS allows the SPA origin, and disallows others
- [ ] CSRF settings do not block legitimate requests

---

## Notes / pitfalls

- **Cross-site cookies**: If SPA and API are on different sites, you usually need:
  - refresh cookie: `SameSite=None; Secure`
  - requests: `credentials: 'include'`
  - CORS: `CORS_ALLOW_CREDENTIALS=true` and explicit origin allow-list (no `*`)
- **RDS connection limits**: be conservative with Gunicorn workers until you add pooling.

