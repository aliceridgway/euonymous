# Phase 7 — Implementation summary

This summarizes work done to implement [`phase-7.md`](./phase-7.md): **OpenAPI + SPA product slices** (auth shell, household hub, repertoire, schedule, menus, shopping lists, invitations/leave/primary UX).

## Backend

- **`drf-spectacular`** added (`pyproject.toml` / `uv.lock`); `drf_spectacular` in `INSTALLED_APPS`; `DEFAULT_SCHEMA_CLASS` and **`SPECTACULAR_SETTINGS`** (title, JWT **bearerAuth**, description noting httpOnly refresh).
- **URLs** (`config/urls.py`): `GET /api/schema/`, **Swagger** `/api/docs/`, **ReDoc** `/api/redoc/`.
- **`meal_planning/interfaces/api/openapi_schema.py`:** response (and shared) serializers documenting JSON shapes for spectacular.
- **`@extend_schema`** on **auth** (`views.py`), **households** (`household_views.py`), **dishes** (`dish_views.py`), **schedule** (`schedule_views.py`), **menus** (`menu_views.py`), **shopping** (`shopping_views.py`) so the exported schema includes request/response bodies and common **`DomainError`** (`detail` + `code`) where applicable.
- **`tests/test_openapi_schema.py`:** smoke test that **`SchemaGenerator`** produces OpenAPI **3.0.3** with `/api/v1/me/` in `paths` (avoids fragile HTTP Accept negotiation in tests).

## Frontend

- **Committed contract:** `frontend/openapi.json` exported via  
  `uv run python manage.py spectacular --file ../frontend/openapi.json --format openapi-json`.
- **Codegen:** `openapi-typescript` devDependency; **`npm run codegen:api`** → `src/api/generated/schema.d.ts`; **`src/api/types.ts`** re-exports key `components['schemas']` types for feature code.
- **`src/lib/apiError.ts`:** `readDomainError` / `errorMessageFromResponse` for `{ detail, code }` handling.
- **Routing** (`src/routes.tsx`, `main.tsx`, `App.tsx`): `/`, `/login`, `/register`, `/invite`; protected **`/households`**, **`/households/:householdId/...`** with **`RequireAuth`**, **`HouseholdLayout`** (nav: Schedule, Repertoire, Menus, Shopping + link back to all households).
- **Pages:** `LoginPage`, `RegisterPage`, `HouseholdsPage` (top bar, primary-picker banner when `?selectPrimary=1`), `SchedulePage` (range + add meal + remove dish), `RepertoirePage` / `DishDetailPage` (recipe CRUD, **remove dish** two-step for `remove_dish_confirmation_required`), `MenusPage` / `MenuDetailPage` (create 1-day menu, edit structure, **apply** with **`apply_menu_range_not_empty`** → overwrite), `ShoppingListsPage` / `ShoppingListDetailPage` (CRUD, merge hint, **import-schedule**).
- **`HouseholdsPanel`:** **Open** link to household schedule; leave → **`navigate('/households?selectPrimary=1')`** when primary selection required; invite errors via **`readDomainError`**.

## Documentation / ops

- **`AGENTS.md`:** OpenAPI URLs, export + `codegen:api` workflow, Swagger authorize note; frontend router overview.

## Verification

- `cd backend && uv run pytest` — green (includes `test_openapi_schema`).
- `cd backend && uv run ruff check . && uv run ruff format --check .` — clean.
- `cd frontend && npm run build` — green.

## Follow-ups (optional)

- Tighten **operationId** collisions in spectacular (warnings today).
- Stricter **runtime** validation using Zod derived from OpenAPI, or **`openapi-zod-client`**, if you want stricter client-side parsing than `response.json()` + TypeScript types.
