# Phase 2 — Household, membership, and invitations

This document expands **Phase 2** from [`documentation/implementation-plan.md`](../implementation-plan.md) into an actionable sequence. It assumes **Phase 1** is complete ([`phase-1/phase-1.md`](../phase-1/phase-1.md), [`phase-1/summary.md`](../phase-1/summary.md)): custom `User` with email login, JWT access header, httpOnly refresh cookie, and `GET /api/v1/me/`.

It aligns with [`documentation/domain-definition.md`](../../domain-definition.md) (domain map, household ownership and membership rules, user stories under *Household Membership*), [`documentation/commands.md`](../../commands.md) (*Household and membership* commands), [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) (Household aggregate: Member, Invitation, invariants), [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) (use cases orchestrate; thin serializers/views), and [`AGENTS.md`](../../AGENTS.md).

## Goal

Introduce the **Household** aggregate and **household-scoped authorization**: users can **create** households (becoming **owner**), **invite** others by email, **accept** invitations into **member** role, **leave** with correct **ownership transfer** or **household deactivation**, and set a **primary household** for multi-household users. All new protected endpoints enforce **membership** (and **owner** where required) in addition to authentication.

## Exit criteria

The phase is complete when:

1. **Persistence:** `Household` (name, active/deactivated lifecycle), `Member` (user + household + role), and `Invitation` (household, email, acceptance workflow with token and expiry) exist with migrations; **primary household** is stored per user (see modeling note below).
2. **Invariants:** Exactly **one** `role=owner` among members of an **active** household; **deactivated** households excluded from normal lists; **sole member leave** deactivates the household; **owner leave** with other members requires a **successor** who becomes owner.
3. **Use cases:** `CreateHousehold`, `InviteMember`, `AcceptInvitation`, `LeaveHousehold`, and `SetPrimaryHousehold` are implemented in the application layer and invoked from the API (behaviour matches [`documentation/commands.md`](../../commands.md)).
4. **API:** Authenticated endpoints to create and list households, fetch detail as a member, invite (owner only), accept invitation (token-based), leave (with successor when required), and set primary household; correct **403/404** when the actor is not authorized (avoid leaking existence across households where product prefers 404).
5. **Email:** Invitation flow **sends** a message (console backend in dev is acceptable); acceptance link is documented and testable (optional **Mailpit** in Compose per parent plan).
6. **Tests:** `pytest` covers happy paths and key rejections (non-owner invite, owner leave without successor, invalid token, already member, email mismatch policy if enforced); Factory Boy adds factories for `Household`, `Member`, `Invitation` as needed.
7. **Frontend (minimal vertical slice):** SPA can **list** households the user belongs to, **create** a household, **set primary**, and complete **accept invitation** after login/register (deep link or pasted token); optional **invite form** for owners (can be API-verified first if UI is deferred, but exit criteria expect **two users sharing one household** end-to-end).
8. **`/me/` or profile extension:** API exposes enough for the UI to show current user, **primary household id**, and **memberships** (or dedicated household list endpoint returns everything needed—document the chosen contract).

## Out of scope for Phase 2

- **Repertoire, schedule, menus, shopping lists** (Phases 3–6).
- **Full account deactivation** and **`TransferHouseholdOwnership`** as a user-facing product flow (command exists in [`documentation/commands.md`](../../commands.md); implement when you add account lifecycle—Phase 8 or a dedicated slice).
- **Household rename** or other metadata beyond `name` unless trivially added with `CreateHousehold` follow-up.
- **Rate limiting** on invite/login (Phase 8 unless pulled forward).
- **OpenAPI / drf-spectacular** (optional anytime).
- **Polished household switcher and full product shell** (Phase 7); Phase 2 only needs enough UI to prove flows.

---

## 1. Domain recap (authoritative rules)

Re-read [`documentation/domain-definition.md`](../../domain-definition.md) (*Business rules — Household ownership*, *User stories — Household Membership*) and [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §1. Implement consistently:

- **Owner** is **derived**: exactly one member with `role=owner`; no separate stored owner pointer.
- **Invite:** owner sends email; recipient registers/logs in; on accept, create **member** with `role=member`.
- **Leave:** delete actor’s membership; **owner** with other members must **nominate successor** (that member becomes owner); **sole member** → **deactivate** household.
- **Primary household:** user-level preference; only one primary; if user leaves primary and has multiple others, they must pick a new primary (or auto-pick when only one remains—match [`documentation/workflows.md`](../../workflows.md) if it elaborates).

Decide explicitly:

- **`AcceptInvitation` — email match:** Whether the authenticated user’s **email must equal** the invitation email (recommended for v1 to prevent token sharing). Document the rule in API error messages.
- **Duplicate pending invites:** Reject second pending invite for same `(household, email)` or idempotent no-op—pick one and test it.

---

## 2. Modeling notes

### 2.1 Primary household

[`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) recommends storing primary household as a **user-level** concern, not inside every household load. Typical shape: **nullable `ForeignKey`** from `User` to `Household`, updated only via `SetPrimaryHousehold` when the user is a member of that household. Clear it or reassign when membership ends (per leave flow).

### 2.2 Public identifiers

Per parent plan, prefer **UUID** primary keys (or a separate `uuid` field exposed in JSON) for `Household`, `Invitation`, and API paths—consistent with later phases for dishes and menus.

### 2.3 Deactivated households

**Soft** flag (e.g. `is_active` on `Household`) rather than hard delete, so historical references remain valid for future audit or support. **List** endpoints return only **active** households the user belongs to.

### 2.4 Roles

Use a constrained set (e.g. **owner**, **member**). Avoid arbitrary RBAC until product requires it.

---

## 3. Infrastructure (ORM)

Place models in **`meal_planning.infrastructure.orm`** (same app as `User`) unless you split apps deliberately.

1. **`Household`:** `id` (UUID), `name`, `is_active` (default true), timestamps as needed.
2. **`Member`:** `user` (FK), `household` (FK), `role` (choices); **`UniqueConstraint`** on `(user, household)`; consider DB constraint or application rule ensuring **exactly one owner per household** (partial unique index on `role=owner` per `household_id` where `household.is_active`, if your DB supports it, or enforce in use case + tests).
3. **`Invitation`:** `household`, `email`, `token` (opaque, unique), `expires_at`, `accepted_at` (nullable), `created_at`; index for lookup by token.
4. **`User`:** add **`primary_household`** nullable FK to `Household` (or one-to-one style—ensure only valid membership).

**Migrations:** additive migration from Phase 1 user table; run on Postgres after Phase 1 migrations.

**Admin:** register `Household`, `Member`, `Invitation` for local debugging (read-only or careful writes).

---

## 4. Application layer (use cases)

Implement commands from [`documentation/commands.md`](../../commands.md):

| Command | Notes |
| --- | --- |
| `CreateHousehold` | Create household + member for actor as **owner**; optionally set as **primary** if user had none. |
| `InviteMember` | Owner only; create invitation; enqueue/send email with link containing **token** (not JWT—opaque random string). |
| `AcceptInvitation` | Load by token; check not expired and not accepted; email match if enforced; create member; mark invitation consumed. |
| `LeaveHousehold` | Branch on sole member / owner with others / non-owner; update successor role; deactivate household when sole member leaves; then **primary household** cleanup (prompt semantics may be API: return **409** with code `PRIMARY_HOUSEHOLD_RESET_REQUIRED` and list of valid households, or auto-assign if only one other—**document chosen behaviour**). |
| `SetPrimaryHousehold` | Verify membership; set user’s `primary_household`. |

Keep **invariants** in domain entities / use case validation, **not** in `Model.save()` as the primary rules home (per charter).

**Ports:** introduce repositories (`HouseholdRepository`, etc.) or queryset abstractions the use cases call; tests can use fakes.

---

## 5. API surface (interfaces layer)

Namespace under **`/api/v1/`** alongside auth routes.

### 5.1 Permissions

- **`IsAuthenticated`** globally or per-view as in Phase 1.
- **Object-level:** custom permission or mixin checks **`Member`** for the target `household_id`.
- **Owner-only:** invite, and any future owner-only actions.

### 5.2 Suggested routes (illustrative)

Adjust names to match your URL style; keep them predictable for the SPA.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/households/` | List active households for current user (with role, name, id). |
| `POST` | `/api/v1/households/` | `CreateHousehold` (`name`). |
| `GET` | `/api/v1/households/{id}/` | Detail if member (optional in v1 if list is enough). |
| `POST` | `/api/v1/households/{id}/invitations/` | `InviteMember` (`email`). |
| `POST` | `/api/v1/invitations/accept/` | `AcceptInvitation` (`token` in body). |
| `POST` | `/api/v1/households/{id}/leave/` | `LeaveHousehold` (`successor_member_id` when required). |
| `PUT` / `PATCH` | `/api/v1/me/` or `/api/v1/me/primary-household/` | `SetPrimaryHousehold` (`household_id`). |

Extend **`GET /api/v1/me/`** to include **`primary_household_id`** and optionally **embedded membership summaries** so the SPA avoids N+1 on boot.

### 5.3 Serializers

Validate **input shape** and **types** only; call use cases from views for writes. Map domain errors to **400/403/404/409** with stable **codes** where helpful for the client.

### 5.4 Open questions to close in implementation

- **404 vs 403** for household detail when user is not a member (product preference).
- **Idempotency** of accept when user already a member.

---

## 6. Email and invitation links

1. **Development:** `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` (or Mailpit SMTP if Compose service exists).
2. **Link shape:** e.g. `{FRONTEND_ORIGIN}/invite?token={token}` (configure via env `FRONTEND_URL` or reuse CORS origin list document).
3. **Security:** token **high entropy**, **single use** on accept, **expiry** (e.g. 7 days, env-tunable); do not put PII in the URL beyond what is necessary.

Document variables in **`.env.example`** (backend and optionally frontend for the invite route base).

---

## 7. Testing

### 7.1 Factories

Add **`HouseholdFactory`**, **`MemberFactory`**, **`InvitationFactory`** under `backend/tests/factories/`, composing with **`UserFactory`**.

### 7.2 API tests

- **Create household:** creator is owner; second household allowed.
- **List:** only member households; deactivated excluded.
- **Invite:** owner succeeds; non-owner **403**; email sent (assert `mail.outbox` if using locmem backend in tests).
- **Accept:** new user joins as member; expired/used token rejected; email mismatch rejected if enforced.
- **Leave (non-owner):** membership removed; primary updated if needed.
- **Leave (owner, multiple members):** without successor **400**; with invalid successor **400**; with valid successor, successor becomes owner.
- **Leave (sole member):** household deactivated; user no longer sees it in list.
- **Set primary:** success when member; **403/400** when not member.

Use **`settings_test`** (SQLite) as in Phase 1 unless you need Postgres-specific constraints—then document a marker for integration tests.

### 7.3 Ruff

Keep **`ruff check`** and **`ruff format --check`** green.

---

## 8. Frontend (`frontend/`)

### 8.1 API client and schemas

- Extend Zod schemas for **household list**, **create**, **me** payload with **primary household**, **accept invitation** request/response.
- Use existing **`apiFetch`** and auth context; new mutations invalidate **`/me/`** and household queries.

### 8.2 Routes / UI (minimal)

- **Household list** + **create** form (name).
- **Set primary** control (select among listed households).
- **Invite** form on a household row or detail (owner-only: hide or disable based on role from API).
- **`/invite` route:** read `token` from query string; if not logged in, redirect to login/register with **return URL**; after session, **POST accept** and show success / error.

### 8.3 State

- TanStack Query: `useQuery` for households and `me`; mutations for create, invite, leave, set primary, accept.

---

## 9. Documentation and runbook

1. Update **[`AGENTS.md`](../../AGENTS.md)** with new endpoints, env vars (`FRONTEND_URL` / invite link, email backend), and how to test two-user invite locally (two browsers or incognito).
2. **`documentation/CHANGELOG.md`:** entry when documentation files change (per repo convention).

---

## 10. Suggested implementation order

| Step | Task |
| --- | --- |
| 1 | ORM models + migrations (`Household`, `Member`, `Invitation`, `User.primary_household`); admin registration |
| 2 | Domain helpers / enums for roles; invariants unit tests |
| 3 | Repositories + use cases (`CreateHousehold`, `SetPrimaryHousehold`) |
| 4 | API: list/create households + extend `GET /me/` |
| 5 | `InviteMember` + email + `POST .../invitations/` |
| 6 | `AcceptInvitation` + accept endpoint + frontend invite route |
| 7 | `LeaveHousehold` + leave endpoint + primary-household edge cases |
| 8 | Factories + full API test matrix |
| 9 | Frontend: list, create, primary, invite, accept flow |
| 10 | AGENTS.md + `.env.example` updates |

---

## 11. Verification checklist

- [ ] Migrations apply on Postgres; admin shows new models.
- [ ] User can create a household and appears as **owner** in list.
- [ ] Owner can invite email; invitee can register/login and **accept**; invitee is **member**.
- [ ] Non-owner cannot invite.
- [ ] Owner with members cannot leave without **successor**; with successor, ownership transfers.
- [ ] Sole member leave **deactivates** household; it disappears from list.
- [ ] **Primary household** can be set only for joined households; leaving triggers correct follow-up (auto or forced choice per your spec).
- [ ] `pytest` green; ruff clean.
- [ ] SPA end-to-end: two users, one shared household.

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../implementation-plan.md) (Phase 2 table).
- Phase 1: [`documentation/implementation-plan/phase-1/phase-1.md`](../phase-1/phase-1.md), [`documentation/implementation-plan/phase-1/summary.md`](../phase-1/summary.md).
- Phase 0: [`documentation/implementation-plan/phase-0/phase-0.md`](../phase-0/phase-0.md).
- Product: [`documentation/domain-definition.md`](../../domain-definition.md), [`documentation/commands.md`](../../commands.md), [`documentation/workflows.md`](../../workflows.md).
- Aggregates: [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md).
- Charter: [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md).
- Runbook: [`AGENTS.md`](../../AGENTS.md).
