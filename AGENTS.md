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
- `frontend/` — Vite React TypeScript SPA (auth, `/me/`, households, `/invite` acceptance flow).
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
- **OpenAPI:** `drf-spectacular` — **Swagger UI** at [`/api/docs/`](http://127.0.0.1:8000/api/docs/), **ReDoc** at [`/api/redoc/`](http://127.0.0.1:8000/api/redoc/), raw schema at [`/api/schema/`](http://127.0.0.1:8000/api/schema/) (JSON if the client sends `Accept: application/vnd.oai.openapi+json`). To refresh the committed contract file for the SPA:

```bash
cd backend && uv run python manage.py spectacular --file ../frontend/openapi.json --format openapi-json
```

Then from `frontend/`: `npm run codegen:api` regenerates `src/api/generated/schema.d.ts`. **Authorize** in Swagger: click **Authorize**, enter `Bearer <access_token>` (short-lived JWT from login/register response).

### Frontend
- React SPA
- Typescript
- Vite
- TanStack Query
- React Hook Form + Zod
- Tailwind
- React Router — authenticated shell: `/login`, `/register`, `/households`, `/households/:householdId/{schedule,repertoire,menus,shopping-lists}` (plus dish/menu/list detail routes).

## How to run (backend)

Requires [uv](https://docs.astral.sh/uv/) on your PATH and Docker for Postgres.

```bash
# From repository root
cp .env.example .env   # set CORS_ALLOWED_ORIGINS for your Vite origin; see Phase 1 auth below
docker compose up -d

cd backend
uv sync
uv run python manage.py migrate
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run python manage.py runserver
```

Create an admin user when needed: `uv run python manage.py createsuperuser` (email + password).

Health check (with runserver up): `GET http://127.0.0.1:8000/health/` → `{"status": "ok"}` (no JWT).

### Phase 1 — Auth and API

- **User model:** `meal_planning.infrastructure.orm.User` (`AUTH_USER_MODEL`), **email** as login identifier (`USERNAME_FIELD`).
- **JWT:** Short-lived **access** token in JSON (`Authorization: Bearer`). **Refresh** token only in an **httpOnly** cookie (default name `refresh_token`, configurable via `REFRESH_COOKIE_*` in `.env`).
- **Rotation:** `ROTATE_REFRESH_TOKENS` and `BLACKLIST_AFTER_ROTATION` are **on** (`rest_framework_simplejwt.token_blacklist`). Each refresh returns a new refresh token and blacklists the previous one.
- **Endpoints (prefix `/api/v1/`):**
  - `POST .../auth/register/` — body: `email`, `password`, `password_confirm`; **201** + `{ "access" }` + refresh cookie (same as login).
  - `POST .../auth/login/` — body: `email`, `password`; **200** + `{ "access" }` + refresh cookie (no refresh in JSON).
  - `POST .../auth/refresh/` — refresh from cookie; **200** + `{ "access" }` + new refresh cookie when rotated.
  - `POST .../auth/logout/` — clears refresh cookie and blacklists the cookie token when valid.
  - `GET .../me/` — **200** + `id`, `email`, `primary_household_id` (nullable UUID), `memberships` (active households); **401** without.
  - `PATCH .../me/` — body: `{ "primary_household_id": "<uuid>" }`; user must be a member of that household; **403** if not.
- **Phase 2 — Households (prefix `/api/v1/`):**
  - `GET/POST .../households/` — list active households for the user (with `role`, `member_id`) or create (`{ "name" }`); creator becomes **owner** and gets **primary** if they had none.
  - `GET .../households/<uuid>/` — detail for members only (**404** if not a member); includes `other_members` (`member_id`, `email`) for leave/successor UX.
  - `POST .../households/<uuid>/invitations/` — body `{ "email" }`; **owner** only; sends invitation email with link `{FRONTEND_URL}/invite?token=...` (set `FRONTEND_URL` to your Vite origin). Duplicate pending invite for same email → **409**.
  - `POST .../invitations/accept/` — body `{ "token" }`; authenticated user’s email must match the invitation; **403** if not; idempotent if already a member.
  - `POST .../households/<uuid>/leave/` — body optional `{ "successor_member_id" }` when **owner** with other members; sole member leave **deactivates** the household. If leaving cleared **primary** and the user still has multiple households, response includes `primary_household_selection_required` and `remaining_household_ids` (use `PATCH /me/` to set primary).
- **Phase 3 — Repertoire (prefix `/api/v1/`):** Member-only; non-members get **404** on household-scoped dish routes. Dish and ingredient names are **unique per household** (case-insensitive, trimmed). List/detail omit **soft-deleted** dishes.
  - `GET/POST .../households/<uuid>/dishes/` — list active dishes or create `{ "name" }` (creates empty **recipe**). Duplicate active name → **409** `duplicate_dish_name`.
  - `GET/PATCH .../households/<uuid>/dishes/<uuid>/` — detail (nested `recipe`: `method`, `url`, `items` with `ingredient_id`, `ingredient_name`, `quantity`, `unit`, `position`) or rename dish `{ "name" }`.
  - `POST .../households/<uuid>/dishes/<uuid>/remove/` — body `{ "confirm_strip_menu_and_schedule": false|true }`. If the dish is referenced on **schedule** or **menus** and confirm is false → **409** `remove_dish_confirmation_required`. Otherwise strips references then soft-deletes. **204** on success.
  - `PATCH .../households/<uuid>/dishes/<uuid>/recipe/` — set/clear `{ "method", "url" }` (at least one key required). Empty/`null` clears.
  - `POST .../households/<uuid>/dishes/<uuid>/recipe-items/` — `{ "ingredient_name", "quantity"?, "unit"? }`; resolves or creates **ingredient** by name. Invalid non-positive `quantity` → **400** `invalid_quantity`.
  - `PATCH/DELETE .../households/<uuid>/recipe-items/<uuid>/` — update line (partial; at least one of `ingredient_name`, `quantity`, `unit`) or delete line. **204** for PATCH/DELETE success.
- **Phase 4 — Schedule (prefix `/api/v1/`):** Member-only; non-members get **404**. Stored **days** exist only when they have at least one **meal**; **mealtime** is unique per day (case-insensitive); the same **dish** at most once per meal. **Dish names** for adding meals use the same trim + case-insensitive rules as repertoire (create active dish + empty recipe when no match). **Read** responses omit soft-deleted dishes. **Mealtime** order in `GET` is by lowercase label, then tie-break by `mealtime`, then `id` (max range **366** inclusive days).
  - `GET .../households/<uuid>/schedule/?start_date=&end_date=` — inclusive ISO dates; **200** + `{ "days": [ { "date", "meals": [ { "id", "mealtime", "dishes": [ { "id", "name", "scheduled_meal_dish_id", "leftovers" } ] } ] } ] }`.
  - `POST .../households/<uuid>/schedule/meals/` — `{ "date", "mealtime", "dish_name", "leftovers"? }` (optional **`leftovers`**, default **false**); **204**. Duplicate dish on that meal → **409** `duplicate_dish_on_meal` with detail containing `has already been added` (per domain).
  - `PATCH .../households/<uuid>/schedule/meal-dishes/<scheduled_meal_dish_id>/` — `{ "leftovers": true|false }`; toggles the meal–dish link. **204**. **404** if the link is not in the household’s schedule.
  - `DELETE .../households/<uuid>/schedule/meals/<meal_id>/dishes/<dish_id>/` — removes the dish; empty meal/day rows are deleted. **404** if meal or link not in household scope.
- **Phase 5 — Menus (prefix `/api/v1/`):** Member-only; non-members get **404**. A **menu** is an ordered list of **days** (sequence positions `0..N-1`); each day has **meals** with **mealtime** (unique per day, case-insensitive) and **dish** references (active household dishes only). Each meal sends either **`dish_ids`** (all **`leftovers=false`**) or **`dishes`**: `[ { "dish_id", "leftovers"? } ]` (not both). **Read** responses omit soft-deleted dishes; each dish includes **`leftovers`**. **Mealtime** order in nested reads matches schedule: lowercase label, then `mealtime`, then `id`. **`PATCH`** may send **`name`** and/or **`days`** (full replacement of the day graph when `days` is present); at least one field required. Reorder days by sending `days` in the desired order (positions are reassigned `0..N-1`). Shrinking *N* is done by sending fewer `days`.
  - `GET/POST .../households/<uuid>/menus/` — list summaries (`id`, `name`, `day_count`) or create `{ "name", "days": [ { "meals": [ { "mealtime", "dish_ids": [uuid,…] } | { "mealtime", "dishes": [ { "dish_id", "leftovers"? } ] } ] } ] }` (at least one day; each day at least one meal; each meal at least one dish). **201** + `{ "id" }`. **400** `validation_error` for invalid structure, unknown/removed dishes, duplicate mealtime on a day, duplicate dish on a meal, or both `dish_ids` and `dishes` on the same meal.
  - `GET/PATCH .../households/<uuid>/menus/<menu_id>/` — detail with `days[].id`, `position`, `meals[].id`, `mealtime`, `dishes[]` (`id`, `name`, `leftovers`), or partial update. **404** if menu not in household.
  - `POST .../households/<uuid>/menus/<menu_id>/apply/` — `{ "start_date", "overwrite_existing": bool }`. Copies menu day *i* to calendar date `start_date + i` for *N* days using **dish ids** and **`leftovers`** on each link (no name-based dish creation). If any **scheduled meals** exist in `start_date .. start_date+N-1` and `overwrite_existing` is **false** → **409** `apply_menu_range_not_empty` (no writes). If **true** or the range is empty of meals, **clears** that inclusive date range on the schedule then applies. **400** if the menu references a removed dish. **204** on success.
- **Phase 6 — Shopping lists (prefix `/api/v1/`):** Member-only; non-members get **404** on household-scoped routes. **Merge key** for lines: **trimmed** `name` (case-sensitive) + **unit bucket** where **`null` and empty string are the same “no unit”**; same key → **one row** with **summed** quantities (manual add and import). Stored quantity is always **positive**; manual add omits `quantity` → **1**. **Item order** in reads is by `id` (creation order). Deleting a list **cascades** items. **`PATCH` on an item** that would duplicate another line’s merge key **merges** into the updated row (quantities summed, **name** left as that row’s values after the patch) and removes the other row.
  - `GET/POST .../households/<uuid>/shopping-lists/` — list summaries (`id`, `name`, `item_count`, `updated_at`) or create optional `{ "name" }`; **201** + `{ "id" }`.
  - `GET/PATCH/DELETE .../households/<uuid>/shopping-lists/<uuid>/` — detail with nested `items` (`id`, `name`, `quantity`, `unit`) or rename `{ "name" }` (**204**) or delete list (**204**).
  - `POST .../households/<uuid>/shopping-lists/<uuid>/items/` — `AddShoppingListItem`: `{ "name", "quantity"?, "unit"? }`; merges on key; **204**. Non-positive `quantity` → **400** `invalid_quantity`.
  - `PATCH/DELETE .../households/<uuid>/shopping-list-items/<uuid>/` — partial item update (at least one of `name`, `quantity`, `unit`) or remove line; **204**.
  - `POST .../households/<uuid>/shopping-lists/<uuid>/import-schedule/` — `{ "start_date", "end_date" }` inclusive ISO dates (same **366**-day cap as schedule reads). **Snapshot:** expands **recipe lines** per **scheduled dish occurrence** in range (days in date order, meals and dishes same order as schedule **GET**), **skipping** occurrences where **`leftovers`** is **true** on the meal–dish link; **no** durable link to schedule afterward. Recipe line **quantity** defaults to **1** if missing; **unit** omitted if missing; consolidates with lines already on the list and within the batch. **Not idempotent** — repeat calls add again. **204** on success; inverted/over-long range → **400** `validation_error`.
- **CORS / cookies (local Vite):** Set `CORS_ALLOWED_ORIGINS` to match the SPA origin (e.g. `http://localhost:5173`). The frontend must call the API with **`credentials: 'include'`** on login, refresh, and logout (implemented in the SPA client). **Use the same hostname** for API and UI where browsers treat cookies strictly (e.g. both `localhost` or both `127.0.0.1`); align `VITE_API_BASE_URL` in `frontend/.env` with that choice. Set **`FRONTEND_URL`** in repo-root `.env` to the same SPA origin so invitation emails contain a working accept link.
- **Email (invites):** Default dev backend is **console** (`EMAIL_BACKEND` in `.env.example`). Use two browsers or incognito to test owner + invitee; invitee opens `/invite?token=...`, signs in or registers with the **invited email**, then accepts.
- **Production:** Set `DEBUG=False`, `REFRESH_COOKIE_SECURE=true`, HTTPS, tight `ALLOWED_HOSTS` and CORS. For cross-site HTTPS you may need `SameSite=None` with `Secure` (document and test carefully).
- **Postgres migrations:** If an existing database was migrated **before** `AUTH_USER_MODEL` pointed at the custom user, Django may report inconsistent migration history. For local dev, reset the Compose volume (`docker compose down -v`) and run `migrate` again, or follow Django’s swap procedure.

**Tests:** `pytest` uses `config.settings_test` (in-memory SQLite) so it does not require Postgres. Production-like checks still use `DATABASE_URL` when you run the app.

### Frontend

Use **Node.js 18.18+** (or 20 LTS). From `frontend/`:

```bash
cp .env.example .env   # set VITE_API_BASE_URL to your Django origin (see CORS note above)
npm install
npm run dev
```

The SPA keeps the **access token in memory** (not `localStorage`). The refresh token stays in the **httpOnly** cookie only. API calls use a small `fetch` wrapper: on **401**, the client attempts **one** refresh via the cookie, then retries the original request once.

Production build: `npm run build`.

**OpenAPI types:** After changing DRF serializers or `extend_schema` annotations, re-export `openapi.json` (backend command above) and run `npm run codegen:api`.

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