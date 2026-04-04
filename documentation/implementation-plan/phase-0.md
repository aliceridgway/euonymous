# Phase 0 — Tooling and skeleton

This document expands **Phase 0** from [`documentation/implementation-plan.md`](../implementation-plan.md) into an actionable sequence. It aligns with [`AGENTS.md`](../../AGENTS.md) (stack and conventions), [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) (layered `meal_planning` package), and the cross-cutting foundations in the parent plan (PostgreSQL from day one, `django-environ`, identifiers, API shape deferred to later phases but layout reserved).

## Goal

Establish a **reproducible dev environment** (Docker Compose for Postgres), a **Django backend** with the charter’s four-layer skeleton (no domain features yet), a **Vite React TypeScript frontend** with the agreed UI/data stack, and **quality tooling** so CI can run lint and an empty-but-green test suite.

## Exit criteria

The phase is complete when:

1. **`docker compose up -d`** starts Postgres (and optional mail catcher if added) with a documented port and healthcheck.
2. **`DATABASE_URL`** (or equivalent via `django-environ`) is documented for **host-run** Django pointing at that Postgres instance.
3. **`uv run python manage.py migrate`** succeeds against an **empty** database on that instance.
4. **Backend:** `uv run pytest` (or documented equivalent) runs **zero tests** and exits **green**; `ruff check` and `ruff format --check` pass on the new tree.
5. **Frontend:** `npm run dev` (or `pnpm`/`yarn` if you standardise one) starts the Vite app; a **stub page** loads that proves Tailwind, TanStack Query, React Hook Form, and Zod are wired (e.g. a trivial form with schema validation and a no-op query).

Optional but recommended before closing the phase: **Dockerfiles** build successfully (backend image, frontend production build image) and the commands are documented from repo root or per package.

## Out of scope for Phase 0

- JWT, users beyond Django defaults, households, or any product aggregates.
- DRF endpoints beyond what Django needs for a health check, if you add one (optional).
- GitHub Actions (the parent plan allows adding CI later; Phase 0 only needs **CI-ready** local commands).

---

## 1. Repository layout and root files

Create the structure introduced in the parent plan (adjust only if the team picks a monorepo tool later):

| Path | Purpose |
| --- | --- |
| `backend/` | Django project root; `pyproject.toml` managed by **uv** |
| `backend/config/` | `settings`, `urls`, `wsgi` / `asgi` |
| `backend/meal_planning/` | Bounded context: `domain`, `application`, `infrastructure`, `interfaces` |
| `backend/manage.py` | Django entrypoint |
| `frontend/` | Vite + React + TypeScript SPA |
| `docker-compose.yml` | Local Postgres (required); optional Mailpit |
| `backend/Dockerfile` | Backend image for CI / prod-like runs |
| `frontend/Dockerfile` | Static build (e.g. nginx) or platform-specific pattern |
| `.env.example` | **No secrets**; copy-paste template for `DATABASE_URL`, `SECRET_KEY`, later JWT/CORS/cookie vars |
| `.dockerignore` | Exclude `__pycache__`, `.venv`, `node_modules`, `.env`, build artefacts |

**Compose networking:** from the host, DB host is `localhost` and the published port (e.g. `5432`). From a future app container, host is the Compose service name (e.g. `postgres`). Document both in `.env.example` comments.

---

## 2. Backend — uv, Django, and configuration

### 2.1 Initialise the Python project

1. Under `backend/`, create a **uv** project (`pyproject.toml`) with **latest stable** dependencies per `AGENTS.md`: Django, django-environ, and (for later phases) djangorestframework, djangorestframework-simplejwt, psycopg / `psycopg[binary]` or equivalent PostgreSQL driver, pytest, pytest-django, factory-boy, ruff.
2. Pin or constrain versions in a way the team agrees on (e.g. minimum versions + lockfile if uv produces one).
3. Add a **single** virtual environment story: developers use `uv sync` / `uv run` from `backend/` (document in stub or in `AGENTS.md` once stable).

### 2.2 Create the Django project

1. Run `django-admin startproject config .` (or equivalent) so settings live in `backend/config/`.
2. Configure **PostgreSQL only** for default development: no SQLite as the long-term default if the plan is “Postgres from day one.”
3. Load configuration with **django-environ**: at minimum `SECRET_KEY`, `DATABASE_URL`, `DEBUG`, `ALLOWED_HOSTS`; leave placeholders in `.env.example` for `CORS_ALLOWED_ORIGINS`, JWT secrets, and email URL for Phase 1+.

### 2.3 Install `meal_planning` as the bounded context package

1. Add `meal_planning` to `INSTALLED_APPS` only when you introduce a minimal Django app under infrastructure (see §3). Until then, the package can exist as a **namespace** without an app config, or use an empty `apps.py` under `meal_planning/infrastructure/orm` per charter—pick one approach and stay consistent with “ORM stays in infrastructure.”
2. Keep **no business logic** in models in Phase 0; if you add a placeholder model for migration sanity, treat it as structural only or skip models until Phase 1.

### 2.4 URLs and runserver sanity

1. Root `urls.py` can expose only Django admin and/or a trivial JSON `{ "status": "ok" }` view for manual checks (optional).
2. Confirm `runserver` starts with `.env` pointing at Compose Postgres.

---

## 3. `meal_planning` package skeleton (charter layout)

Create **directories and `__init__.py` files** (and optional `.gitkeep` only if empty dirs are omitted by git) matching [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) §3:

```text
meal_planning/
  domain/
    entities/
    value_objects/
    services/
    exceptions.py
  application/
    commands/
    dto/
    use_cases/
    ports/
  infrastructure/
    orm/
    repositories/
    services/
    mappers/
  interfaces/
    api/
    web/
```

**Phase 0 content:**

- Add **minimal docstrings or README snippets** in `meal_planning/` only if the team wants orientation; otherwise empty packages are fine.
- **Do not** put framework imports under `domain/` or `application/` except through future ports.
- Reserve **`interfaces/api/`** for DRF in later phases; **`interfaces/web/`** for non-API surfaces if any.

---

## 4. Quality tooling — Ruff and pytest

### 4.1 Ruff

1. Configure **ruff** in `pyproject.toml` (lint + format) consistent with [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) if it specifies rules; otherwise use sensible defaults (line length, isort-compatible imports, Django-aware rules if available).
2. Add a **format** and **check** command documented for local use (e.g. `uv run ruff check .` and `uv run ruff format .` from `backend/`).

### 4.2 pytest and pytest-django

1. Add `pytest.ini` or `[tool.pytest.ini_options]` in `pyproject.toml` with `DJANGO_SETTINGS_MODULE=config.settings` (or your settings module path).
2. Register **pytest-django** and point **pythonpath** / `testpaths` at `backend` as needed so `uv run pytest` discovers tests under `backend/tests/` or `meal_planning/**/tests/`.
3. Commit an **empty** `tests/` package or a single `test_placeholder.py` that contains no tests—or one trivial `def test_ci_stub(): assert True` if you prefer proving the harness **runs** a test. The parent plan’s exit allows **zero tests green**; choose one convention and document it.

### 4.3 Factory Boy

1. Add **factory-boy** to dependencies and a **`conftest.py`** stub or `tests/factories/` package with no factories yet, so Phase 2+ can add `User` / `Household` factories without restructuring.

---

## 5. Frontend — Vite, React, TypeScript, Tailwind, TanStack Query, RHF, Zod

### 5.1 Scaffold

1. Create `frontend/` with **Vite** + **React** + **TypeScript** (latest stable template).
2. Add **Tailwind** per current Vite + Tailwind integration docs.
3. Install **TanStack Query**, **React Hook Form**, and **Zod** (and `@hookform/resolvers` for Zod integration).

### 5.2 Stub page (proof of wiring)

Implement a minimal route (e.g. `/` or `/dev/stub`) that:

- Renders a **form** with React Hook Form + **zodResolver** and one field with a visible validation error on submit.
- Mounts a **QueryClientProvider** and uses **useQuery** for a static or mocked query (e.g. `queryKey: ['stub']`, `queryFn` returning a constant) so DevTools or UI shows “loaded” state.

No backend coupling is required; optional `VITE_API_BASE_URL` in `.env.example` for Phase 1.

### 5.3 Lint/format (optional in Phase 0)

If the template does not include ESLint, add it when the team cares; not strictly required by the parent Phase 0 table.

---

## 6. Docker Compose

### 6.1 Postgres service

1. **`docker-compose.yml`** at repo root:
   - Image: pinned major (e.g. `postgres:16`) for reproducibility.
   - **Named volume** for data.
   - **Healthcheck** (`pg_isready` or equivalent).
   - **Published port** to host (e.g. `5432:5432`).
   - Environment: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` aligned with `.env.example`.

### 6.2 Optional Mailpit (or similar)

1. Add a **mail catcher** service and document `EMAIL_URL` / Django email backend for local invite testing in Phase 2.
2. Keep it **optional** so minimal Phase 0 still passes exit criteria without it.

### 6.3 Developer workflow

Document the **default path** from the parent plan: infrastructure in Docker; **Django and Vite on the host** for fast reload. Commands to capture (in `AGENTS.md` when stable):

```bash
docker compose up -d
cd backend && uv run python manage.py migrate
cd backend && uv run pytest
cd frontend && npm run dev
```

---

## 7. Dockerfiles and `.dockerignore`

### 7.1 Backend Dockerfile (`backend/Dockerfile`)

1. Multi-stage is optional; minimum is: install uv or copy lockfile, `uv sync --frozen` (or install from pyproject), copy source, set `CMD` for **gunicorn/uvicorn** later; for Phase 0, `CMD` can run **migrations + runserver** only for smoke, or document **build-only** CI step.
2. Ensure **non-root** user if policy requires it (can be Phase 8 if deferred).

### 7.2 Frontend Dockerfile (`frontend/Dockerfile`)

1. **Build stage:** `npm ci`, `vite build`.
2. **Serve stage:** nginx or distroless static server; document **build args** for `VITE_*` if needed.

### 7.3 `.dockerignore`

Exclude: `**/__pycache__`, `.venv`, `node_modules`, `*.pyc`, `.env`, `.git`, frontend `dist`, coverage artefacts.

### 7.4 CI smoke (recommended)

Add a short note in this file or in `AGENTS.md` once stable: CI runs `docker build -f backend/Dockerfile …` and `docker build -f frontend/Dockerfile …` from documented context paths.

---

## 8. Suggested implementation order

| Step | Task |
| --- | --- |
| 1 | Root layout: `docker-compose.yml`, `.env.example`, `.dockerignore` |
| 2 | `docker compose up -d`; verify Postgres health |
| 3 | `backend/` uv project + Django + environ + Postgres settings |
| 4 | `meal_planning/` folder skeleton + `INSTALLED_APPS` wiring as needed |
| 5 | `migrate` on empty DB |
| 6 | Ruff + pytest-django + green run |
| 7 | `frontend/` Vite scaffold + Tailwind + deps |
| 8 | Stub page (Query + Form + Zod) |
| 9 | Dockerfiles + document build commands |
| 10 | Update **`AGENTS.md`** with **Tech stack** / **How to run** once commands are stable (per parent plan documentation maintenance) |

---

## 9. Verification checklist

- [ ] `docker compose up -d` — Postgres healthy.
- [ ] `.env` from `.env.example` — `manage.py migrate` succeeds.
- [ ] `uv run pytest` — green (zero or stub test).
- [ ] `ruff check` / `ruff format --check` — pass.
- [ ] `npm run dev` — stub page shows form validation and query success path.
- [ ] `docker build` for backend and frontend — succeeds (if adopted in this phase).

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../implementation-plan.md) (Phase 0 table, Docker section, repository layout).
- Domain and later commands: [`documentation/domain-definition.md`](../domain-definition.md), [`documentation/commands.md`](../commands.md) (not implemented in Phase 0).
- Layer rules: [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) §§3–5.
