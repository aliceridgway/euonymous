# Phase 1 implementation summary

This note records what was **implemented** against [`documentation/implementation-plan/phase-1/phase-1.md`](../implementation-plan/phase-1/phase-1.md). For goals, exit criteria, and sequence, use that plan.

## Scope

Phase 1 adds **first-class user identity** for the API and SPA: registration and login, **JWT access** in the `Authorization` header, **refresh tokens only in an httpOnly cookie**, **rotating refresh tokens with blacklist**, a **protected** current-user endpoint, **pytest** coverage, and a **minimal login UI** with **one** automatic refresh-and-retry on **401**. **Household-scoped authorization** is explicitly deferred to Phase 2.

## Backend (`backend/`)

### User model and admin

- **Custom user** in [`meal_planning/infrastructure/orm/models.py`](../../backend/meal_planning/infrastructure/orm/models.py): subclasses `AbstractUser` with **`username` removed**, **`email` unique** and **`USERNAME_FIELD = "email"`**, custom **`UserManager`** (`create_user` / `create_superuser` by email).
- **`AUTH_USER_MODEL`** = `meal_planning_infra_orm.User` in [`config/settings.py`](../../backend/config/settings.py).
- **Migration** [`meal_planning/infrastructure/orm/migrations/0001_initial.py`](../../backend/meal_planning/infrastructure/orm/migrations/0001_initial.py).
- **Admin** [`meal_planning/infrastructure/orm/admin.py`](../../backend/meal_planning/infrastructure/orm/admin.py): `UserAdmin` lists and edits by email.

### Settings: JWT, CORS, cookies, DRF

- **`rest_framework_simplejwt.token_blacklist`** installed; **`ROTATE_REFRESH_TOKENS`** and **`BLACKLIST_AFTER_ROTATION`** enabled; access/refresh lifetimes from env (`ACCESS_TOKEN_LIFETIME_MINUTES`, `REFRESH_TOKEN_LIFETIME_DAYS`).
- **DRF** defaults: **`JWTAuthentication`**, global **`AllowAny`** with **`IsAuthenticated`** on protected views (e.g. `/me/`).
- **`django-cors-headers`**: `CorsMiddleware`, **`CORS_ALLOWED_ORIGINS`** and **`CORS_ALLOW_CREDENTIALS = True`** from env; **`CSRF_TRUSTED_ORIGINS`** from env for cookie-related CSRF trust where needed.
- **Refresh cookie** settings: `REFRESH_COOKIE_NAME`, `REFRESH_COOKIE_SECURE`, `REFRESH_COOKIE_SAMESITE`, `REFRESH_COOKIE_PATH` (see repo-root [`.env.example`](../../.env.example)).

### API (`meal_planning/interfaces/api/`)

- **Cookie helpers** [`cookies.py`](../../backend/meal_planning/interfaces/api/cookies.py): set/clear refresh cookie using settings-driven name, path, `SameSite`, `Secure`, and refresh lifetime max-age.
- **Serializers** [`serializers.py`](../../backend/meal_planning/interfaces/api/serializers.py): **`RegisterSerializer`** (email, password, confirm, Django password validators, duplicate-email check); login uses SimpleJWT’s pair serializer with **`email` + `password`**.
- **Views** [`views.py`](../../backend/meal_planning/interfaces/api/views.py):
  - **`CookieTokenObtainPairView`** — JSON body returns **`access` only**; **`Set-Cookie`** for refresh (not in JSON).
  - **`CookieTokenRefreshView`** — reads refresh from cookie; returns **`access`**; sets new refresh cookie when rotation supplies a new token.
  - **`RegisterView`** — **201** + same token/cookie behaviour as login.
  - **`LogoutView`** — **204**; blacklists refresh from cookie when possible; clears cookie.
  - **`MeView`** — **GET** **`/api/v1/me/`** → `{ id, email }` for authenticated user.
- **Routes** [`urls.py`](../../backend/meal_planning/interfaces/api/urls.py) mounted under **`/api/v1/`** in [`config/urls.py`](../../backend/config/urls.py). **`GET /health/`** stays public.

### Testing and tooling

- **`config/settings_test.py`**: **in-memory SQLite** for pytest so **`migrate` on Postgres is not required** to run tests.
- **`pyproject.toml`**: `DJANGO_SETTINGS_MODULE = config.settings_test` under `[tool.pytest.ini_options]`.
- **Tests** [`tests/test_auth_api.py`](../../backend/tests/test_auth_api.py): register (success + duplicate email), login (cookie + access, bad credentials), refresh (with/without cookie), `/me/` (401 / 200), logout (cookie cleared).
- **`UserFactory`** [`tests/factories/user.py`](../../backend/tests/factories/user.py) with hashed default password.

### Dependencies

- **`django-cors-headers`** added in [`pyproject.toml`](../../backend/pyproject.toml) (with `uv.lock` updated).

## Frontend (`frontend/`)

- **`VITE_API_BASE_URL`** in [`frontend/.env.example`](../../frontend/.env.example); client default falls back to **`http://localhost:8000`** when unset ([`src/api/client.ts`](../../frontend/src/api/client.ts)).
- **API client** [`src/api/client.ts`](../../frontend/src/api/client.ts): **`credentials: 'include'`** for cookie-backed auth; **in-memory access token**; **`apiFetch`** attaches Bearer and on **401** (non-auth paths) performs **one** **`/api/v1/auth/refresh/`** then **retries once**; **`bootstrapSessionRefresh`** deduplicates initial refresh under React StrictMode.
- **Auth context** [`src/context/AuthContext.tsx`](../../frontend/src/context/AuthContext.tsx): session bootstrap, **`useQuery`** for `/me/`, login/logout mutations, TanStack Query invalidation.
- **UI** [`src/App.tsx`](../../frontend/src/App.tsx): login form (**React Hook Form + Zod**), signed-in state, sign out.
- **Schemas** [`src/schemas/auth.ts`](../../frontend/src/schemas/auth.ts): Zod types for login response and `/me/`.
- **`src/vite-env.d.ts`**: `ImportMetaEnv` for `VITE_API_BASE_URL`.

## Documentation and configuration

- **[`AGENTS.md`](../../AGENTS.md)** updated: Phase 1 endpoints, JWT/cookie/rotation policy, CORS and **same hostname** guidance for cookies, Postgres migration reset note when swapping `AUTH_USER_MODEL`, pytest vs app database.
- **Repo-root [`.env.example`](../../.env.example)** expanded with JWT lifetimes, CORS/CSRF, and refresh cookie variables.

## Operational note

- **`manage.py migrate`** uses **`DATABASE_URL`** (Compose Postgres on **5433** by default). If Postgres is not running, migrate fails with **connection refused**; start the DB with **`docker compose up -d`** from the repo root before migrating.

## Plan checklist vs this work

The Phase 1 plan’s implementation order and exit criteria (custom user, cookie refresh, protected `/me/`, tests, frontend login + 401→refresh, env documentation) are **addressed** in code and runbook.

**Explicitly still out of scope** (per plan): households, invitations, email delivery, OAuth/social login, rate limiting, OpenAPI.

## References

- Plan: [`documentation/implementation-plan/phase-1/phase-1.md`](../implementation-plan/phase-1/phase-1.md)
- Phase 0 summary: [`documentation/implementation-plan/phase-0/summary.md`](../implementation-plan/phase-0/summary.md)
- Agent runbook: [`AGENTS.md`](../../AGENTS.md)
