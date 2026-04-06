# Implementation plan

A phased path from an empty repo to a shippable Euonymous product. It follows `AGENTS.md` (Django + DRF + JWT, PostgreSQL, React + Vite + TanStack Query, and so on), **Docker** for local PostgreSQL (Compose) and deployable images, `contributing/django-coding-charter.md` (clean architecture, use-case-driven design), and the product specs in `documentation/domain-definition.md`, `documentation/aggregate-boundaries.md`, `documentation/commands.md`, and `documentation/workflows.md`.

## Goals and constraints

- **Product:** household-scoped repertoire, schedule, menus, shopping lists, and membership flows as documented.
- **Backend:** business rules stay out of Django models’ `save()` / `clean()` and out of serializers as primary logic homes; use explicit use cases that map to `documentation/commands.md` where practical.
- **Auth:** access token for API authorization; refresh token in an **httpOnly** cookie; document CORS and cookie settings for the SPA origin.
- **Quality:** `pytest` + `pytest-django`, Factory Boy, `ruff` format/lint; frontend types aligned with API contracts (Zod schemas mirroring DRF or OpenAPI).

## Repository layout (proposed)

Introduce this when implementation starts (and later summarize in `AGENTS.md`):

```text
euonymous/
  backend/                 # Django project root (pyproject.toml / uv)
    config/                  # settings, urls, wsgi/asgi
    meal_planning/           # bounded context package
      domain/
      application/
      infrastructure/
      interfaces/
    manage.py
  frontend/                  # Vite + React + TypeScript
  documentation/             # existing product docs
  contributing/
  docker-compose.yml         # local dependencies (Postgres; optional dev mail)
  backend/Dockerfile         # backend image (CI, production-like runs)
  frontend/Dockerfile        # frontend static build or dev server image as needed
  .env.example
```

The charter’s `meal_planning/` package maps to the four layers (`domain`, `application`, `infrastructure`, `interfaces`). Django “apps” under `infrastructure/orm` or a thin `apps` folder are an implementation detail as long as ORM models stay infrastructure and use cases orchestrate.

## Docker

**Local development (default path):** run infrastructure with Docker Compose so every developer gets the same PostgreSQL version and ports. Keep the Django and Vite processes on the host (`uv run`, `npm run dev`) for fast reloads unless you later add optional compose services that mount the source tree.

- **`docker-compose.yml`:** at minimum a `postgres` service with a named volume for data, healthcheck, and published port (e.g. `5432`). Optionally add **Mailpit** (or similar) for invite and auth-related email in development; point `EMAIL_URL` / Django email settings at it.
- **`DATABASE_URL`:** from the host, use `localhost` and the mapped port; from a containerized app service, use the compose service name as hostname.
- **`backend/Dockerfile`:** multi-stage if useful: install deps with `uv`, run `gunicorn`/`uvicorn` (or `manage.py` for one-off tasks). Use for CI image builds, manual “run like prod” checks, and deployment.
- **`frontend/Dockerfile`:** production-oriented build stage (`npm ci`, `vite build`) serving static assets via nginx or your platform’s static host; optional second target for a dev server only if you containerize the SPA.
- **`.dockerignore`:** exclude `__pycache__`, `.venv`, `node_modules`, and local env files to keep builds small and deterministic.

**CI:** build the same Dockerfiles (or a compose `build` graph) in the pipeline so regressions in container layout are caught early; run `pytest` inside the backend image or on the runner with a Postgres service container—pick one approach and document it in `AGENTS.md` when stable.

**Production / Phase 8:** treat the backend image plus managed PostgreSQL (or a compose stack on a VM) as the deployment unit; document registry, env injection, migrations (entrypoint or release phase), and cookie/`Secure` settings for the real HTTPS origin.

## Cross-cutting foundations (do early)

1. **Environment:** `django-environ`, `.env.example` for `DATABASE_URL`, `SECRET_KEY`, JWT signing, email backend, `CORS_ALLOWED_ORIGINS`, cookie flags (`Secure`, `SameSite`) for production vs local HTTP. Include compose-oriented examples (e.g. Postgres user, db name, port) next to host-native overrides if you support both.
2. **PostgreSQL:** use from day one; provision it via Docker Compose for local dev; enforce household-scoped uniqueness with DB constraints where possible (dish name, ingredient name, schedule invariants supplemented in domain/use cases).
3. **API shape:** resource-oriented DRF endpoints grouped by aggregate, with use cases invoked from views/serializers’ `create`/`update` only as thin adapters—or dedicated action endpoints for commands like `ApplyMenuToSchedule` and `ImportScheduledMealsToShoppingList`.
4. **Identifiers:** prefer UUIDs for public ids to simplify client merging and logs; keep internal serial keys if useful for joins.
5. **Soft delete:** `RemoveDish` requires a strategy (flag + filtered querysets, manager); plan migrations for stripping foreign references from menus and schedule in the same transaction as marking the dish deleted.

---

## Phase 0 — Tooling and skeleton

| Deliverable | Notes |
| --- | --- |
| `uv` project, Django install | Latest stable per `AGENTS.md`. |
| Django project + `meal_planning` package skeleton | Folders per charter: `domain`, `application` (`use_cases`, `commands`, `ports`, `dto`), `infrastructure`, `interfaces`. |
| `ruff`, `pytest`, `pytest-django`, Factory Boy | CI-ready `pytest` run; optional GitHub Actions later. |
| Vite React TS app | Tailwind, TanStack Query, React Hook Form + Zod stub page. |
| Docker Compose | `postgres` (required); optional mail catcher; documented `docker compose up -d` and `DATABASE_URL` for host-run Django. |
| Dockerfiles | Backend (and frontend build) images sufficient for CI smoke build; document `docker build` from repo root or per package. |

**Exit:** `docker compose up -d` brings up Postgres; `manage.py migrate` on empty DB against that instance; backend test suite runs zero tests green; frontend dev server runs (against the same DB URL pattern).

---

## Phase 1 — Users and authentication

| Deliverable | Notes |
| --- | --- |
| User model | Default `AbstractUser` unless you need email-as-username; align with invitation flow (email on invite). |
| JWT issuance and refresh | Access token (short-lived) in `Authorization` header; refresh token in httpOnly cookie; rotation policy documented. |
| DRF permission classes | Authenticated user baseline; household-scoped permissions added in Phase 2. |
| Frontend login / refresh | TanStack Query + API client that attaches bearer token and handles 401 → refresh once. |

**Exit:** register/login (or admin-only bootstrap for MVP), authenticated API smoke test; SPA can call a protected ping endpoint.

---

## Phase 2 — Household, membership, invitations

Implements household aggregate boundaries from `documentation/aggregate-boundaries.md` and commands under “Household and membership” in `documentation/commands.md`.

| Deliverable | Notes |
| --- | --- |
| Persistence | `Household`, `Member` (user + household + role), optional `Invitation` with token/expiry. |
| Use cases | `CreateHousehold`, `InviteMember`, `AcceptInvitation`, `LeaveHousehold`, `SetPrimaryHousehold`; ownership transfer rules from `domain-definition.md`. |
| API | CRUD/list for households the user belongs to; invite and accept endpoints; leave + set primary. |
| Constraints | Exactly one `role=owner` per active household; deactivate household when sole member leaves. |
| Email | Start with console backend; swap to real provider for invite links. |

**Exit:** two users can share a household; owner can invite; member can leave; primary household behaviour matches workflows.

---

## Phase 3 — Repertoire: ingredients, dishes, recipes

| Deliverable | Notes |
| --- | --- |
| Persistence | `Ingredient` (household, unique name), `Dish` (household, unique name, soft-delete flag), `Recipe` (1:1 with dish), `RecipeItem` (ingredient FK, optional quantity/unit). |
| Use cases | `CreateDish`, recipe line CRUD, `SetRecipeMethod`, `SetRecipeUrl`, `RemoveDish` with confirmation path when dish referenced by menu or schedule. |
| API | Dish list/detail; nested or sub-routes for recipe lines. |
| Domain rules | Positive quantity when present; recipe may have zero lines; ingredient creation on new names when updating lines (`documentation/domain-definition.md`). |

**Exit:** full repertoire CRUD in API; soft-delete strips menu and schedule references when confirmed (orchestration per aggregate doc).

---

## Phase 4 — Schedule

| Deliverable | Notes |
| --- | --- |
| Persistence | `Day` (household + date), `Meal` (day + mealtime), M2M or through model for meal–dish links; unique `(day, mealtime)`. |
| Use cases | `ScheduleMeal` (create dish by name if missing), `RemoveDishFromScheduledMeal` (cascade delete meal/day). |
| API | Read schedule by date range; write endpoints for add/remove. |
| Errors | Duplicate dish on same meal → `'<dish-name> has already been added'`. |

**Exit:** schedule matches `documentation/workflows.md` “Add meal” and “Remove dish from meal”.

---

## Phase 5 — Menus

| Deliverable | Notes |
| --- | --- |
| Persistence | `Menu` (household, name), `MenuDay` (ordered index), `Meal` analogue under menu day (reuse pattern from schedule: mealtime + dish links). |
| Use cases | `CreateMenu`, `UpdateMenu` (including reorder days and change N with invariants), `ApplyMenuToSchedule` (overwrite vs cancel when range has meals). |
| API | Menu CRUD; apply action with explicit overwrite flag or two-step response. |

**Exit:** applying a menu replaces the chosen date range when user confirms; editing a menu does not retroactively change the schedule.

---

## Phase 6 — Shopping lists

| Deliverable | Notes |
| --- | --- |
| Persistence | `ShoppingList`, `ShoppingListItem` (name, quantity default 1, optional unit). |
| Use cases | `CreateShoppingList`, `AddShoppingListItem` (merge same name+unit), `UpdateShoppingListItem`, `RemoveShoppingListItem`, `DeleteShoppingList`, `ImportScheduledMealsToShoppingList` (snapshot, consolidate duplicates). |
| API | List CRUD; import action with date range. |

**Exit:** manual merge behaviour and import behaviour match `documentation/domain-definition.md` shopping list rules.

---

## Phase 7 — Frontend product slices

Work can start earlier in parallel; this phase completes the product UX.

| Slice | Notes |
| --- | --- |
| Auth shell | Login, logout, household switcher, primary household indicator. |
| Repertoire UI | Dish form, recipe editor, delete with warning when scheduled/on menu. |
| Schedule UI | Calendar or list by date; add meal by dish name + mealtime. |
| Menu UI | Builder with N days; apply flow with overwrite modal. |
| Shopping lists | Editor with merge feedback; import from date range. |
| Invitations | Owner invite form; deep link handling for accept. |
| OpenAPI | **`drf-spectacular`** on Django; **OpenAPI codegen** in the SPA (TypeScript types, optional Zod) — see [`documentation/implementation-plan/phase-7/phase-7.md`](documentation/implementation-plan/phase-7/phase-7.md) §2.4. |

---

## Phase 8 — Hardening and operations

| Item | Notes |
| --- | --- |
| Migrations strategy | Squash only after stabilizing; never rewrite history on shared branches. |
| Indexes | `(household_id, date)` on days; `(household_id, name)` on dishes and ingredients; FK indexes as needed for schedule imports. |
| Rate limiting / abuse | Login and invite endpoints. |
| Observability | Structured logging for use case failures; optional Sentry. |
| Deployment (EC2) | Treat this phase as “**deployable to EC2**”, not just documentation. Use **Gunicorn** and **WhiteNoise**. See checklist below. |

### Phase 8 checklist — deploy backend to EC2 (Gunicorn + WhiteNoise)

#### Runtime topology (assumed for this repo)

- **Frontend**: static build hosted on **S3/CloudFront**.
- **Backend**: Django on an **EC2 instance** behind **nginx** (TLS terminates on nginx).
- **Database**: **RDS PostgreSQL**.
- **Process manager**: **systemd** running **Gunicorn** (not `runserver`).

If your topology changes later (ALB termination, Docker on EC2, etc.), update these assumptions and the cookie/CORS settings below accordingly.

#### Deliverables

- **Gunicorn process**:
  - Add Gunicorn as a dependency and document the production command (e.g. `gunicorn config.wsgi:application`).
  - Ensure the WSGI app runs with `DEBUG=False` and fails fast when required env vars are missing.
- **WhiteNoise static files**:
  - Add `whitenoise` and configure `STATIC_ROOT` + WhiteNoise middleware.
  - Choose a WhiteNoise storage (e.g. `CompressedManifestStaticFilesStorage`) and document it.
  - Make `collectstatic --noinput` part of the deploy/release procedure.
- **nginx reverse proxy + TLS**:
  - Document an nginx site config that:
    - Terminates TLS (HTTP → HTTPS redirect).
    - Proxies `/api/` (or the whole site) to Gunicorn’s local port.
    - Serves `/static/` from `STATIC_ROOT` (optional; WhiteNoise can serve static too—pick one approach and keep it consistent).
  - Document proxy headers (`X-Forwarded-Proto`, `X-Forwarded-For`) and corresponding Django settings (`SECURE_PROXY_SSL_HEADER`).
- **systemd service**:
  - Add a systemd unit file template for the backend service (env file path, working directory, exec command, restart policy).
  - Include a deploy note for log access via `journalctl`.
- **Release steps (migrate + static)**:
  - Define an explicit, repeatable release procedure:
    - `python manage.py migrate`
    - `python manage.py collectstatic --noinput`
    - restart the systemd service
  - Document rollback expectations (migrations are forward-moving unless you have explicit down-migration support).
- **Production settings (security + cookies)**:
  - **Required**:
    - `DEBUG=False`, `SECRET_KEY` from env, `ALLOWED_HOSTS` from env.
    - `CSRF_TRUSTED_ORIGINS` set for the CloudFront SPA origin.
    - `SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT=True` (when TLS terminates at nginx).
  - **CORS / credentials**:
    - `CORS_ALLOWED_ORIGINS` includes the CloudFront SPA origin.
    - `CORS_ALLOW_CREDENTIALS=True` if using cookie-based refresh (this repo does).
  - **Refresh cookie flags**:
    - `REFRESH_COOKIE_SECURE=true` in production.
    - Pick `SameSite` based on how the SPA calls the API:
      - If the SPA is on a different site (common with CloudFront + separate API domain), you will likely need `SameSite=None` **and** `Secure`.
      - If you proxy the API under the same site as the SPA, `Lax` can work.
    - Document these choices and test in a real browser against the production origins.
- **Health checks**:
  - Keep `GET /health/` no-auth and lightweight; document it as the EC2/nginx health endpoint.
- **Logging / observability**:
  - Ensure logs go to stdout/stderr (captured by journald via systemd).
  - Add a minimal request log (method, path, status, duration) and structured error logs for use-case failures; optionally add Sentry.
- **RDS considerations**:
  - Document `DATABASE_URL` shape, security group rules, and connection limits.
  - Consider connection pooling (later) if you scale workers up.

---

## Dependency overview

```mermaid
flowchart LR
  P0[Phase 0 Skeleton]
  P1[Phase 1 Auth]
  P2[Phase 2 Household]
  P3[Phase 3 Repertoire]
  P4[Phase 4 Schedule]
  P5[Phase 5 Menus]
  P6[Phase 6 Shopping lists]
  P7[Phase 7 Frontend]
  P8[Phase 8 Hardening]
  P0 --> P1 --> P2 --> P3
  P3 --> P4
  P3 --> P5
  P4 --> P6
  P5 --> P6
  P2 --> P7
  P3 --> P7
  P4 --> P7
  P5 --> P7
  P6 --> P7
  P7 --> P8
```

Menus depend on dishes only for references; shopping list import depends on schedule + recipes. Frontend can trail each API phase by one sprint if desired.

---

## Testing strategy (throughout)

- **Domain:** pure unit tests for invariants (meal uniqueness, merge rules, menu apply window).
- **Use cases:** tests with fake repositories / in-memory implementations via ports (`application/ports`).
- **API:** `pytest-django` + DRF APIClient for happy paths and key rejections (403 wrong household, duplicate dish on meal).
- **Factories:** Factory Boy for `User`, `Household`, `Dish`, scheduled trees to avoid fixture sprawl.

---

## Documentation maintenance

When commands or rules change in code, update `documentation/commands.md` or `domain-definition.md` as agreed by the team. After layout and run commands stabilize, add **How to run** to `AGENTS.md` per its own instructions, including `docker compose` for dependencies and how to run backend/frontend against it.

---

## Deliberate deferrals

- Inventory, recipe suggestions, nutrition, budgeting (`domain-definition.md` out of scope).
- Real-time collaboration and optimistic locking (add if multi-tab editing becomes a problem).
- Mobile apps (web-first).

This plan is a sequence guide, not a fixed estimate: phases can be split into smaller PRs per aggregate or per use case as long as vertical slices stay deployable and tested.
