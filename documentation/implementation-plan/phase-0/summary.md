# Phase 0 implementation summary

This note records what was **implemented** against [`phase-0.md`](phase-0.md) (the Phase 0 plan). For the intended sequence and exit criteria, keep using the plan doc itself.

## Scope

Phase 0 establishes tooling and skeleton only: **no** JWT wiring, households, or product features beyond a health check and UI stub.

## Repository and local infrastructure

- **Root [`docker-compose.yml`](../../../docker-compose.yml)** — PostgreSQL 16, named volume, `pg_isready` healthcheck, published port default **`5433:5432`** so host-run Django is less likely to connect to a *different* Postgres already bound to `5432`. Override with `POSTGRES_PUBLISH_PORT` if needed.
- **[`.env.example`](../../../.env.example)** — `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL` aligned with Compose (including port **5433**), comments for host vs future in-network hostname `postgres`, and placeholders for CORS / JWT / email.
- **Root [`.dockerignore`](../../../.dockerignore)** and **[`.gitignore`](../../../.gitignore)** — excludes venvs, `node_modules`, `.env`, build artefacts, etc.
- **Optional Mailpit** from the plan was **not** added (explicitly optional in §6.2).

## Backend (`backend/`)

- **uv** project: [`pyproject.toml`](../../../backend/pyproject.toml), [`uv.lock`](../../../backend/uv.lock), Python **3.13** (see [`.python-version`](../../../backend/.python-version) if present).
- **Dependencies** (per `AGENTS.md`): Django, django-environ, DRF, djangorestframework-simplejwt (for later phases), `psycopg[binary]`, pytest, pytest-django, factory-boy, ruff — declared in `pyproject.toml` (test/lint tools are not split into a separate uv group yet).
- **Django project** [`config/`](../../../backend/config/) — settings load **repo-root** `.env` when present; **`DATABASE_URL`** via django-environ with a dev default pointing at `127.0.0.1:5433`; **PostgreSQL only** (no SQLite as the long-term default).
- **`meal_planning`** package with charter-style layers: `domain/`, `application/`, `infrastructure/` (including Django app **`meal_planning.infrastructure.orm`** with `OrmConfig`), `interfaces/`; [`domain/exceptions.py`](../../../backend/meal_planning/domain/exceptions.py) defines a minimal `DomainError` base. ORM `models.py` / `admin.py` / `views.py` are placeholders only.
- **URLs** — Admin plus **`GET /health/`** returning `{"status": "ok"}`.
- **Quality** — Ruff (lint + format) and pytest-django configured under `[tool.ruff]` / `[tool.pytest.ini_options]` in `pyproject.toml`. Tests live under [`backend/tests/`](../../../backend/tests/) with a small CI stub test, empty [`tests/factories/`](../../../backend/tests/factories/), and [`conftest.py`](../../../backend/tests/conftest.py) stub.
- **Migrations** — Django built-in apps migrated successfully against Compose Postgres when `DATABASE_URL` matches the published port.

## Frontend (`frontend/`)

- **Vite 5**, **React 18**, **TypeScript**, **Tailwind CSS 3** (PostCSS + `tailwind.config.js`), **TanStack Query**, **React Hook Form**, **Zod**, **`@hookform/resolvers`**.
- **Version choice** — Vite 7 / Tailwind 4 / React 19 require newer Node; the pinned stack targets **Node 18.x** compatibility (AGENTS recommends **Node 18.18+** or 20 LTS for tooling that enforces engine ranges).
- **Stub page** at `/` — `QueryClientProvider` in [`main.tsx`](../../../frontend/src/main.tsx); `useQuery` with key `['stub']`; form with `zodResolver` and visible validation error on empty submit; Tailwind utility classes for layout.
- **[`frontend/.env.example`](../../../frontend/.env.example)** — commented optional `VITE_API_BASE_URL` for Phase 1+.
- **[`frontend/.dockerignore`](../../../frontend/.dockerignore)** — keeps `node_modules` and `dist` out of image build context.

## Docker images

- **[`backend/Dockerfile`](../../../backend/Dockerfile)** — `uv sync --frozen --no-dev`, default `CMD` runs migrate then `runserver` (smoke / dev parity; not production hardening).
- **[`frontend/Dockerfile`](../../../frontend/Dockerfile)** — multi-stage `npm ci` + `vite build`, nginx serves `dist`.
- Build commands documented in [`AGENTS.md`](../../../AGENTS.md); backend container needs a reachable **`DATABASE_URL`** if using the default `CMD`.

## Documentation and agent instructions

- **[`AGENTS.md`](../../../AGENTS.md)** — repository layout, **How to run** (backend, frontend, optional `docker build`), default DB port **5433**, health URL.

## Plan checklist vs this work

The suggested steps in [phase-0.md §8](phase-0.md) (root layout → Compose → backend → skeleton → migrate → ruff/pytest → frontend → stub → Dockerfiles → AGENTS) are **covered**.

**Still optional / not done here**

- Mail catcher service and `EMAIL_URL` wiring (plan §6.2).
- GitHub Actions (out of scope for Phase 0 per plan).
- Ticking items in [phase-0.md §9 Verification checklist](phase-0.md) (documentation housekeeping).

## References

- Plan: [`phase-0.md`](phase-0.md)
- Parent plan: [`../implementation-plan.md`](../implementation-plan.md)
- Agent runbook: [`AGENTS.md`](../../../AGENTS.md)
