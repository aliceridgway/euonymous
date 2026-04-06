## Phase 8 implementation summary

Implemented the Phase 8 EC2 hardening plan (Gunicorn + WhiteNoise + nginx + systemd templates) and verified the backend still passes tests and lint.

### Backend changes

- **Dependencies** (`backend/pyproject.toml`)
  - Added **Gunicorn** and **WhiteNoise**.
- **Production-oriented settings** (`backend/config/settings.py`)
  - Added `DJANGO_ENV` / `IS_PRODUCTION` and a **production guard** that raises when `DJANGO_ENV=production` but `SECRET_KEY` is still the dev default.
  - Enabled **WhiteNoise**:
    - middleware: `whitenoise.middleware.WhiteNoiseMiddleware`
    - `STATIC_URL` set to `/static/`
    - `STATIC_ROOT` set to `backend/staticfiles`
    - `CompressedManifestStaticFilesStorage`
  - Added nginx/TLS proxy support:
    - `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`
    - `SECURE_SSL_REDIRECT` defaults to `True` in production
  - Added baseline secure cookies in production:
    - `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` default to `True` in production
  - Added HSTS settings with env overrides:
    - `SECURE_HSTS_SECONDS` defaults to `3600` in production (override via env)
    - `SECURE_HSTS_INCLUDE_SUBDOMAINS` and `SECURE_HSTS_PRELOAD` exposed via env (defaults `False`)
- **Gunicorn config** (`backend/config/gunicorn.conf.py`)
  - Added a conservative config (bind/workers/threads/timeout via env; logs to stdout/stderr).

### Ops templates and docs added

- **systemd unit template**: `ops/systemd/euonymous-backend.service`
- **backend env template**: `ops/env/backend.env.example` (includes CORS/CSRF + refresh cookie `SameSite=None` defaults for CloudFront SPA)
- **nginx TLS reverse proxy example**: `ops/nginx/euonymous-backend.conf`
  - Includes a basic `limit_req` example and stricter limits for auth endpoints.
- **Release checklist**: `ops/RELEASE.md` (migrate, collectstatic, restart, verify)

### Verification performed

- **Dependency sync**: `uv sync`
- **Static files**: `python manage.py collectstatic --noinput` succeeded
- **Deploy checks**: `python manage.py check --deploy` run (warnings remain unless HSTS include-subdomains/preload are enabled and a strong random `SECRET_KEY` is used)
- **Test suite**: `pytest` passed
- **Lint/format**: `ruff check .` and `ruff format --check .` passed

### Follow-ups / decisions to finalize for production

- **Cookie SameSite**: if the SPA (CloudFront) and API are on different sites/origins, `REFRESH_COOKIE_SAMESITE=None` + `REFRESH_COOKIE_SECURE=true` is required for refresh-cookie auth to work in modern browsers.
- **HSTS**: decide if you want `SECURE_HSTS_INCLUDE_SUBDOMAINS=true` and `SECURE_HSTS_PRELOAD=true` (these are impactful and should be enabled only when you’re confident about HTTPS across subdomains).

