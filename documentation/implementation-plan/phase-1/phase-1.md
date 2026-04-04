# Phase 1 — Users and authentication

This document expands **Phase 1** from [`documentation/implementation-plan.md`](../implementation-plan.md) into an actionable sequence. It builds on **Phase 0** ([`phase-0/phase-0.md`](../phase-0/phase-0.md), [`phase-0/summary.md`](../phase-0/summary.md)): Django + DRF + `djangorestframework-simplejwt` already declared, Postgres and `meal_planning` skeleton in place, frontend stub with TanStack Query / RHF / Zod.

It aligns with [`AGENTS.md`](../../AGENTS.md) (JWT access in header, **refresh token in an httpOnly cookie**), [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) (thin interface layer; no business rules in serializers as their primary home), and defers **household-scoped** authorization to **Phase 2**.

## Goal

Introduce a **first-class user identity** for the API and SPA: sign-up and sign-in (or a documented admin/bootstrap path for early demos), **short-lived access tokens** for `Authorization: Bearer`, **long-lived refresh tokens** delivered and renewed via **httpOnly cookies**, and a **protected API surface** plus **frontend flows** that obtain tokens, call protected endpoints, and **recover from expiry** with a single refresh retry.

## Exit criteria

The phase is complete when:

1. **User persistence:** A project `User` model is configured (`AUTH_USER_MODEL`) and migrated; users can be created through the chosen path (public registration endpoint and/or documented superuser/bootstrap).
2. **JWT pair issuance:** Authenticated clients receive an **access token** in the JSON body (or agreed response shape) and a **refresh token** in a **httpOnly** cookie on login (and on refresh when rotation is enabled).
3. **Token refresh:** Clients can obtain a new access token using the refresh cookie without sending the refresh token in JSON; behaviour matches the documented **rotation** (or no-rotation) policy.
4. **DRF baseline:** Default API authentication uses JWT; **unauthenticated** requests to protected views get **401**; **no household checks** yet (that is Phase 2).
5. **Smoke API:** A **protected** endpoint (e.g. `GET /api/v1/me/` or `/api/v1/auth/ping/`) returns **200** with a valid access token and **401** without.
6. **Tests:** `pytest` covers login, refresh, and protected access (happy path + key failures); factories include a `User` factory.
7. **Frontend:** The SPA can **log in**, store the access token in memory (or sessionStorage per team choice—document it), attach it to API requests, and on **401** perform **one** refresh attempt before surfacing an error or redirecting to login.
8. **Cross-origin dev:** `CORS` and, if cookie-based refresh is used cross-site, **`CSRF_TRUSTED_ORIGINS`** / SameSite settings are documented for **local** Vite (`http://localhost:5173`) vs **production** HTTPS.

## Out of scope for Phase 1

- **Households, memberships, invitations, primary household** (Phase 2; see [`documentation/domain-definition.md`](../../domain-definition.md) and [`documentation/commands.md`](../../commands.md)).
- **Household-scoped permissions** or object-level rules (Phase 2+).
- **Email sending** for verification or invites (Phase 2; optional Mailpit remains optional).
- **OAuth / social login**, passwordless, MFA, CAPTCHA, and **rate limiting** (defer to Phase 8 unless you pull forward a minimal login throttle).
- **OpenAPI / drf-spectacular** (optional anytime).

---

## 1. User model

### 1.1 Subclass `AbstractUser`

1. Add a **custom user** in **`meal_planning.infrastructure.orm`** (or a dedicated `users` app under infrastructure if you prefer separation—stay consistent with “ORM in infrastructure”).
2. Set **`AUTH_USER_MODEL`** in settings to that model before your first user migration (Phase 0 should not have created conflicting user tables; if it did, follow Django’s documented swap procedure).
3. **Username vs email:** The parent plan allows default `AbstractUser` **or** email-as-username. **Recommendation:** prefer **email as unique identifier** for login if it reduces friction before Phase 2 invitations (invites are email-based in the domain map). If you keep username, document how invite email maps to `User` in Phase 2.
4. Fields beyond defaults are **not required** for Phase 1 unless product needs them; avoid scope creep.

### 1.2 Migrations

1. Generate and apply migrations for the new user model.
2. Document **creating a superuser** for local admin and manual testing: `uv run python manage.py createsuperuser`.

---

## 2. Django settings — auth, JWT, CORS, cookies

### 2.1 Installed apps and REST framework

1. Add **`rest_framework_simplejwt`** (and **`django-cors-headers`** if the SPA is on a different origin in dev).
2. Configure **`REST_FRAMEWORK`** defaults:
   - **`DEFAULT_AUTHENTICATION_CLASSES`**: JWT authentication (SimpleJWT).
   - **`DEFAULT_PERMISSION_CLASSES`**: `IsAuthenticated` **or** `AllowAny` globally with explicit `IsAuthenticated` on protected views—pick one convention and apply it consistently (explicit per-view is often clearer during early phases).

### 2.2 SimpleJWT — access and refresh lifetimes

1. Set **`ACCESS_TOKEN_LIFETIME`** (short, e.g. 5–15 minutes) and **`REFRESH_TOKEN_LIFETIME`** (longer, e.g. 1–7 days) via env-backed values in `settings` for tunability across environments.
2. Choose **refresh rotation**:
   - **Rotating refresh tokens** (recommended): each refresh issues a new refresh token; old one invalidated (pair with **`BLACKLIST_AFTER_ROTATION`** if using the blacklist app).
   - If using blacklist: add **`rest_framework_simplejwt.token_blacklist`** to `INSTALLED_APPS` and run migrations.
3. Document the policy in this repo (short subsection in [`AGENTS.md`](../../AGENTS.md) or a comment block in settings): rotation on/off, blacklist, cookie name(s).

### 2.3 httpOnly cookie for refresh token

1. **Do not** return the refresh token in JSON for browser clients if the product standard is cookie-only storage (AGENTS.md). Typical pattern:
   - **Login** view: after validating credentials, build refresh (and optionally access) with SimpleJWT; set **`Set-Cookie`** on the response for the refresh token (**httpOnly**, **`Secure`** in production, **`SameSite=Lax`** or **`Strict`** depending on same-site vs cross-subdomain deployment).
   - **Refresh** view: read refresh from **cookie**, validate, return **new access token** in body; if rotating, set **new** refresh cookie.
2. Implement via **subclassed** SimpleJWT views or thin wrappers in **`meal_planning.interfaces.api`** so cookie names, paths, and max-age stay in one place.
3. **CSRF:** For cookie-based refresh with SPA on another origin, align with Django’s CSRF guidance: e.g. **same-site** cookies where possible, or **double-submit / header** patterns if you use session-based CSRF—document the chosen approach. Many SPAs use **`SameSite=Lax`** for refresh POST from same registrable domain or **`None` + `Secure`** only over HTTPS in production.

### 2.4 CORS and allowed origins

1. Set **`CORS_ALLOWED_ORIGINS`** (or regex) from env (see `.env.example`): e.g. `http://localhost:5173` for Vite.
2. If the refresh endpoint uses cookies cross-origin, enable **`CORS_ALLOW_CREDENTIALS = True`** and ensure the frontend uses **`fetch`/`axios` with `credentials: 'include'`** for login and refresh.
3. Add **`CSRF_TRUSTED_ORIGINS`** as needed when using cookie + session CSRF patterns.

### 2.5 Environment variables (`.env.example`)

Document and wire (names illustrative—keep consistent in code):

| Variable | Purpose |
| --- | --- |
| `ACCESS_TOKEN_LIFETIME_MINUTES` | Short-lived JWT |
| `REFRESH_TOKEN_LIFETIME_DAYS` | Long-lived refresh |
| `JWT_SIGNING_KEY` or `SECRET_KEY` | Signing (SimpleJWT often uses `SECRET_KEY`; separate signing key optional) |
| `CORS_ALLOWED_ORIGINS` | Comma-separated origins |
| `CSRF_TRUSTED_ORIGINS` | If applicable |
| `REFRESH_COOKIE_NAME` | e.g. `refresh_token` (document default) |
| `REFRESH_COOKIE_SECURE` | `false` local HTTP, `true` production |

---

## 3. API surface (interfaces layer)

### 3.1 Registration (optional but typical)

1. **`POST /api/v1/auth/register/`** (or `/users/`): creates user with validated password (and email/username per model).
2. **Validation:** Use DRF serializer for **input shape and password strength** only; user creation can call **`User.objects.create_user`** in the view or a tiny **`RegisterUser`** use case if you want symmetry with the charter—Phase 1 has minimal domain rules, so a thin view is acceptable.
3. **Response:** Align with login (issue tokens + set refresh cookie) **or** return **201** without tokens and require a separate login—document the chosen UX.

### 3.2 Login

1. **`POST /api/v1/auth/login/`** (or use SimpleJWT’s **`TokenObtainPairView`** subclass): validate credentials, return **access** in JSON, set **refresh** httpOnly cookie.

### 3.3 Refresh

1. **`POST /api/v1/auth/refresh/`**: read refresh from cookie; return new access; rotate refresh cookie if enabled.

### 3.4 Logout (recommended)

1. **`POST /api/v1/auth/logout/`**: clear refresh cookie (set empty / max-age 0); if using blacklist, blacklist the current refresh **jti** when feasible.
2. Ensures the browser does not keep a valid refresh after “logout.”

### 3.5 Protected smoke and current user

1. **`GET /api/v1/me/`** (or **`/api/v1/auth/ping/`**): returns minimal user payload (`id`, `email`/`username`) for **200** when authenticated.
2. **`GET /health/`** remains **public** (Phase 0); do not require JWT for ops checks unless you later add an internal variant.

### 3.6 URL layout

1. Namespace API routes (e.g. **`api/v1/`**) so later household and resource routes stay consistent.

---

## 4. Application and domain layers (Phase 1)

Phase 1 auth is mostly **framework and infrastructure**. Optional cleanliness:

- Add **`application/use_cases/register_user.py`** (or `authenticate_user`) that takes a **port** for user persistence if you want tests without Django; otherwise **defer** ports until Phase 2 when household use cases dominate.
- **No** household or membership logic in Phase 1.

---

## 5. Testing

### 5.1 API tests (`pytest-django` + APIClient)

1. **Register** (if implemented): creates user, expected status codes for duplicate email/username.
2. **Login:** returns access, sets **`Set-Cookie`** for refresh (assert cookie present, httpOnly flag where test client exposes it).
3. **Refresh:** with cookie, returns new access; with missing/invalid cookie, **401**.
4. **`/me/`:** **401** without header; **200** with `Authorization: Bearer <access>`.
5. **Logout:** cookie cleared (or blacklist prevents reuse if implemented).

Use **`django.contrib.auth.get_user_model()`** in tests for portability.

### 5.2 Factory Boy

1. Add **`UserFactory`** under `backend/tests/factories/` with sensible defaults (email, password).

### 5.3 Ruff

1. Keep **`ruff check`** / **`ruff format --check`** green after changes.

---

## 6. Frontend (`frontend/`)

### 6.1 Configuration

1. Set **`VITE_API_BASE_URL`** (e.g. `http://127.0.0.1:8000`) in `.env.example` and document in [`AGENTS.md`](../../AGENTS.md).

### 6.2 API client

1. Central **`fetch` or axios wrapper** that:
   - Prefixes the API base URL.
   - Attaches **`Authorization: Bearer <access_token>`** when present.
   - For **login / refresh / logout**, sends **`credentials: 'include'`** so cookies flow.

### 6.3 Token storage

1. **Access token:** Prefer **memory** (React state/context) to reduce XSS impact; **sessionStorage** is a trade-off (document). **Avoid localStorage** for access tokens unless the team explicitly accepts the risk.
2. **Refresh token:** **Only** in httpOnly cookie (never in JS).

### 6.4 TanStack Query integration

1. On **401** from an API call: **once**, call refresh (cookie sent automatically), update access token, **retry** the original request; if refresh fails, clear session and redirect or show login.
2. Avoid infinite retry loops (flag or dedicated query client middleware pattern).

### 6.5 Login UI

1. Replace or extend the Phase 0 stub with a **minimal login form** (React Hook Form + Zod): email/username + password; on success, store access token and invalidate/refetch any “current user” query.
2. Optional: show **logged-in state** using **`GET /me/`** with `useQuery`.

### 6.6 Types and Zod

1. Define **Zod schemas** for login response (access token shape) and **`/me/`** payload so the client stays aligned with DRF responses.

---

## 7. Security and production notes (brief)

1. **`DEBUG=False`:** enforce **`Secure`** cookies, HTTPS, strict **`ALLOWED_HOSTS`**, and tight CORS.
2. **Token leakage:** Never log access or refresh tokens; avoid echoing tokens in error messages.
3. **Password storage:** Django’s default PBKDF2 (or configured hasher) is sufficient; do not add custom password hashing in Phase 1.

---

## 8. Suggested implementation order

| Step | Task |
| --- | --- |
| 1 | Custom user model + migration + `AUTH_USER_MODEL` |
| 2 | Install/configure **cors-headers** and **simplejwt**; env vars in `.env.example` |
| 3 | Subclass JWT views: login + refresh with **httpOnly refresh cookie**; optional blacklist migrations |
| 4 | Register endpoint (if desired) + logout cookie clear |
| 5 | **`GET /me/`** (or ping) + URL include under `api/v1/` |
| 6 | API tests + `UserFactory` |
| 7 | Frontend API client, token handling, **401 → refresh → retry** |
| 8 | Login page wired to backend; verify end-to-end against Compose Postgres |
| 9 | Update **`AGENTS.md`** with auth env vars, cookie/CORS notes, and any new run instructions |

---

## 9. Verification checklist

- [ ] `AUTH_USER_MODEL` migrated; superuser can be created.
- [ ] Login returns access JSON and sets httpOnly refresh cookie (dev tools / test assertion).
- [ ] Refresh with cookie returns new access; invalid/missing cookie → 401.
- [ ] `/me/` (or equivalent) returns 200 with bearer token, 401 without.
- [ ] Logout clears refresh cookie (and blacklist works if enabled).
- [ ] `uv run pytest` green for new tests; ruff clean.
- [ ] SPA: login succeeds; authenticated request to `/me/` works; after access expiry, refresh path restores access without full re-login (manual or automated check).
- [ ] `.env.example` documents CORS, cookie, and JWT-related variables.

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../implementation-plan.md) (Phase 1 table, auth and cross-cutting foundations).
- Phase 0: [`documentation/implementation-plan/phase-0/phase-0.md`](../phase-0/phase-0.md), [`documentation/implementation-plan/phase-0/summary.md`](../phase-0/summary.md).
- Product context (users in households later): [`documentation/domain-definition.md`](../../domain-definition.md).
- Layer rules: [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md).
- Runbook: [`AGENTS.md`](../../AGENTS.md).
