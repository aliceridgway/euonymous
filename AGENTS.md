# Agent instructions — Euonymous

## What this project is

A **meal planning** app: households maintain a repertoire of dishes, schedule meals, build reusable menus, and generate shopping lists. The product goal is low cognitive load planning and fewer grocery trips.

## Source of truth

**Domain language, scope, aggregates, business rules, and user stories** live in:

`documentation/domain-definition.md`

When naming entities, fields, or behaviors in code, **match that document** (e.g. Dish vs Recipe, Menu vs MenuDay, how meals reference repertoire dishes). When behavior is ambiguous, **infer from the business rules and user stories** sections there—not from general meal-app assumptions.

**Explicitly out of scope** unless the user asks otherwise: inventory tracking, recipe suggestions, nutrition, budgeting (see *Out of Scope* in the domain doc).

## Repository layout

- `documentation/` — Product and agent docs (domain definition, implementation plans).
- `backend/` — Django project (`config/`, `manage.py`), **uv** + `pyproject.toml` / `uv.lock`, bounded context package `meal_planning/` (charter layers), tests under `backend/tests/`.
- `frontend/` — Vite React TypeScript SPA (Phase 0 scaffold pending if not yet present).
- `docker-compose.yml` — Local PostgreSQL (default host port **5433** to avoid clashing with a local Postgres on 5432; override with `POSTGRES_PUBLISH_PORT`).
- `.env.example` — Copy to repo-root `.env` for Django (`DATABASE_URL`, `SECRET_KEY`, etc.).

## Conventions for implementation

- Prefer **household-scoped** uniqueness and rules as defined in the domain doc (dish names, ingredient names, schedule/meal constraints, shopping list merge rules).
- Respect **derived vs stored** modeling notes where they affect persistence design.
- **Destructive or security-sensitive changes** (data deletion, auth, migrations): summarize impact and align with the domain doc before assuming shortcuts.

## Secrets and safety

- Do not commit API keys, tokens, or production credentials. Use environment variables or local config excluded from version control.

## Tech Stack

For all packages, use the latest stable version.

### Project-wide
- Docker 

### Backend
- Django
- django-environ
- Authentication using JSON web tokens. Store refresh tokens in a httpOnly cookie
- Serve requests from the front-end using Django REST Framework
- PostgreSQL for data persistence
- pytest + pytest-django
- factoryboy
- ruff for linting and formatting
- uv for package management

### Frontend
- React SPA
- Typescript
- Vite
- TanStack Query
- React Hook Form + Zod
- Tailwind

## How to run (backend, Phase 0)

Requires [uv](https://docs.astral.sh/uv/) on your PATH and Docker for Postgres.

```bash
# From repository root
cp .env.example .env   # adjust SECRET_KEY and vars if needed
docker compose up -d

cd backend
uv sync
uv run python manage.py migrate
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run python manage.py runserver
```

Health check (with runserver up): `GET http://127.0.0.1:8000/health/` → `{"status": "ok"}`.

### Frontend (Phase 0)

Use **Node.js 18.18+** (or 20 LTS). From `frontend/`:

```bash
npm install
npm run dev
```

Stub UI at `/` exercises Tailwind, TanStack Query, React Hook Form, and Zod. Production build: `npm run build`.

### Docker images (optional smoke)

From repository root (requires `DATABASE_URL` reachable from the backend container when using the default `CMD`):

```bash
docker build -f backend/Dockerfile -t euonymous-backend:local backend
docker build -f frontend/Dockerfile -t euonymous-frontend:local frontend
```

## Code Style (Backend)
Refer to `contributing/django-coding-charter.md` for style guidelines.

### Changes to documentation
When changes to any file in the `documentation` directory are made, then please add an entry to `documentation/CHANGELOG.md`. Include the prompt that triggered the change, the changed file, a timestamp and a short summary of the change.