# Phase 2 implementation summary

This note records what was **implemented** against [`documentation/implementation-plan/phase-2/phase-2.md`](./phase-2.md). For goals, exit criteria, and sequence, use that plan.

## Scope

Phase 2 adds the **Household** aggregate and **household-scoped access**: create households (creator is **owner**), **invite** by email with opaque token and expiry, **accept** invitations (invited **email** must match the signed-in user), **leave** with **ownership transfer** or **household deactivation** when sole member, and **primary household** on the user. **`GET` / `PATCH` `/api/v1/me/`** exposes memberships and primary id for the SPA.

## Backend (`backend/`)

### ORM models and admin

- **`Household`**, **`Member`** (`MemberRole`: owner / member), **`Invitation`** (partial unique pending invite per household + email), **`User.primary_household`** in [`meal_planning/infrastructure/orm/models.py`](../../../backend/meal_planning/infrastructure/orm/models.py).
- **Migration** [`0002_household_membership.py`](../../../backend/meal_planning/infrastructure/orm/migrations/0002_household_membership.py).
- **Admin** [`admin.py`](../../../backend/meal_planning/infrastructure/orm/admin.py): `HouseholdAdmin`, `MemberAdmin`, `InvitationAdmin`; `UserAdmin` includes **`primary_household`**.

### Settings

- **`FRONTEND_URL`**, **`INVITATION_EXPIRY_DAYS`**, **`DEFAULT_FROM_EMAIL`**, **`EMAIL_BACKEND`** (console by default) in [`config/settings.py`](../../../backend/config/settings.py).
- **Tests** [`config/settings_test.py`](../../../backend/config/settings_test.py): **`EMAIL_BACKEND`** = locmem; **`FRONTEND_URL`** for invite links in tests.

### Application and domain layers

- **Domain errors** [`meal_planning/domain/exceptions.py`](../../../backend/meal_planning/domain/exceptions.py): `NotFoundError`, `ForbiddenError`, `ConflictError`, `ValidationError` (with optional **`code`**), mapped to HTTP in the API layer.
- **DTOs** [`application/dto/household.py`](../../../backend/meal_planning/application/dto/household.py); **port** [`application/ports/household_repository.py`](../../../backend/meal_planning/application/ports/household_repository.py).
- **Use cases** [`application/use_cases/household.py`](../../../backend/meal_planning/application/use_cases/household.py): thin orchestration over the repository port.
- **Repository** [`infrastructure/repositories/django_household_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_household_repository.py): transactional create/list/invite/accept/leave/set-primary; **`BaseUserManager.normalize_email`** for invites and accept; **`send_mail`** with `{FRONTEND_URL}/invite?token=...`; primary cleared / auto-set when leaving per plan (multi-household → **`primary_household_selection_required`** + **`remaining_household_ids`** in leave response).

### API (`meal_planning/interfaces/api/`)

- **`domain_errors.py`**: `domain_error_response()` for domain exceptions.
- **Serializers** [`serializers.py`](../../../backend/meal_planning/interfaces/api/serializers.py): household create, invite, accept, leave, **`MePatchSerializer`** (`primary_household_id`).
- **`household_views.py`**: list/create households; detail (member-only **404**; includes **`other_members`** for successor selection); invite (**owner** only); leave; accept invitation.
- **`views.py` — `MeView`**: **GET** adds **`primary_household_id`** and **`memberships`**; **PATCH** sets primary household.
- **Routes** [`urls.py`](../../../backend/meal_planning/interfaces/api/urls.py): `households/`, `households/<uuid>/`, `households/<uuid>/invitations/`, `households/<uuid>/leave/`, `invitations/accept/`.

### Testing and tooling

- **Factories** [`tests/factories/household.py`](../../../backend/tests/factories/household.py): `HouseholdFactory`, `MemberFactory`, `InvitationFactory`; exported from [`tests/factories/__init__.py`](../../../backend/tests/factories/__init__.py).
- **Tests** [`tests/test_household_api.py`](../../../backend/tests/test_household_api.py): create/list, deactivated excluded, invite (email outbox, non-owner **403**, duplicate pending **409**), accept (success, wrong email, expired, idempotent already-member), leave (non-owner, owner without successor, transfer, sole deactivates), **PATCH** primary, detail **404** non-member.
- **`test_auth_api.py`**: **`GET /me/`** asserts **`primary_household_id`** and **`memberships`** shape.

## Frontend (`frontend/`)

- **`react-router-dom@6`**: **`BrowserRouter`** in [`src/main.tsx`](../../../frontend/src/main.tsx); routes **`/invite`** → [`src/pages/InvitePage.tsx`](../../../frontend/src/pages/InvitePage.tsx), catch-all → [`App.tsx`](../../../frontend/src/App.tsx).
- **`InvitePage`**: token from query or paste; sign-in / **register** (uses **`POST /api/v1/auth/register/`**); **accept** via **`apiFetch`**; invalidates **`me`** and **`households`** on success.
- **`HouseholdsPanel`** [`src/components/HouseholdsPanel.tsx`](../../../frontend/src/components/HouseholdsPanel.tsx): list/create households, set primary (**PATCH `/me/`**), owner invite, leave with successor **select** when detail provides **`other_members`**; alert when **`primary_household_selection_required`** after leave.
- **Auth** [`src/context/AuthContext.tsx`](../../../frontend/src/context/AuthContext.tsx): **`register`** mutation alongside login/logout.
- **Schemas** [`src/schemas/auth.ts`](../../../frontend/src/schemas/auth.ts) (extended **`meResponseSchema`**, **`registerFormSchema`**); [`src/schemas/household.ts`](../../../frontend/src/schemas/household.ts) (rows, detail, accept/leave responses).

## Documentation and configuration

- **[`AGENTS.md`](../../../AGENTS.md)**: Phase 2 endpoints, **`FRONTEND_URL`**, invitation email and two-browser testing note.
- **Repo-root [`.env.example`](../../../.env.example)**: **`FRONTEND_URL`**, **`INVITATION_EXPIRY_DAYS`**, **`DEFAULT_FROM_EMAIL`**, **`EMAIL_BACKEND`** notes.

## Operational notes

- Run **`uv run python manage.py migrate`** after pulling (migration **`0002_household_membership`**). Requires Postgres up if using **`DATABASE_URL`** (same as Phase 1).
- Invitations: with console email, copy the **token** or open the printed **`/invite?token=`** link; invitee must use the **invited email** when signing in or registering.

## Plan checklist vs this work

Phase 2 plan items (persistence, invariants, use cases, API, email, tests, minimal SPA, extended **`/me/`**) are **implemented**.

**Explicitly still out of scope** (per plan and parent roadmap): repertoire / schedule / menus / shopping lists (later phases), full account deactivation / **`TransferHouseholdOwnership`**, rate limiting, OpenAPI, polished Phase 7 shell.

## References

- Plan: [`documentation/implementation-plan/phase-2/phase-2.md`](./phase-2.md)
- Phase 1 summary: [`documentation/implementation-plan/phase-1/summary.md`](../phase-1/summary.md)
- Agent runbook: [`AGENTS.md`](../../../AGENTS.md)
