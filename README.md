# Euonymous

A **meal planning** app for households to maintain a repertoire of dishes, schedule meals, build reusable menus, and generate shopping lists — with a focus on low cognitive load planning and fewer grocery trips.

- **Domain language & rules**: `documentation/domain-definition.md` (source of truth)
- **What’s explicitly out of scope** (unless you choose to add it): inventory tracking, recipe suggestions, nutrition, budgeting

## Repository layout

- `backend/` — Django + DRF API (managed with **uv**)
- `frontend/` — Vite + React + TypeScript SPA
- `documentation/` — product docs and implementation plans
- `docker-compose.yml` — local PostgreSQL (defaults to host port **5433**)
- `ops/` — production notes (systemd, env examples)
- `humans/` - Human-written notes

## Quickstart (local development)

### Prerequisites

- Docker (for PostgreSQL)
- Python **3.13+**
- [uv](https://docs.astral.sh/uv/)
- Node.js **18.18+** (or 20 LTS)

### 1) Start Postgres

From the repository root:

```bash
cp .env.example .env
docker compose up -d
```

The default DB URL is configured for host-run Django talking to Compose Postgres on port **5433**:

- `DATABASE_URL=postgresql://euonymous:euonymous_dev@localhost:5433/euonymous`

### 2) Run the backend (Django)

```bash
cd backend
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

- **Health check**: `GET http://127.0.0.1:8000/health/` → `{"status":"ok"}`
- **API docs**:
  - Swagger UI: `http://127.0.0.1:8000/api/docs/`
  - ReDoc: `http://127.0.0.1:8000/api/redoc/`
  - Schema: `http://127.0.0.1:8000/api/schema/`

### 3) Run the frontend (Vite SPA)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

## Configuration notes (CORS + auth cookies)

Auth uses short-lived JWT **access** tokens (sent as `Authorization: Bearer ...`) and a **refresh token** stored only in an **httpOnly cookie**.

- **CORS**: set `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` in the repo-root `.env` to your Vite dev origin (defaults cover `http://localhost:5173` and `http://127.0.0.1:5173`).
- **Cookie hostnames**: for local dev, use the same hostname for API + UI (e.g. both `localhost`) to avoid browser cookie oddities.
- **Frontend requests**: refresh/login/logout must send `credentials: 'include'` so the refresh cookie is included.

## Tests and linting

Backend:

```bash
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Notes:

- `pytest` uses `config.settings_test` (SQLite in-memory), so it does **not** require Postgres.

## OpenAPI contract and frontend types

After changing DRF serializers or schema annotations, refresh the OpenAPI JSON used by the SPA and re-generate types:

```bash
cd backend
uv run python manage.py spectacular --file ../frontend/openapi.json --format openapi-json
```

Then:

```bash
cd frontend
npm run codegen:api
```

## Production deployment notes

See `ops/RELEASE.md` for the current EC2 + systemd + gunicorn release procedure, and `ops/env/backend.env.example` for an example backend env file.

