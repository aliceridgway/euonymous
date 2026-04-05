# Phase 7 — Frontend product slices

This document expands **Phase 7** from [`documentation/implementation-plan.md`](../../implementation-plan.md) into an actionable sequence. It assumes **Phases 1–6** are complete: JWT + httpOnly refresh, households and invitations, **repertoire**, **schedule**, **menus**, and **shopping lists** APIs as documented in [`AGENTS.md`](../../../AGENTS.md).

It aligns with [`documentation/domain-definition.md`](../../domain-definition.md), [`documentation/workflows.md`](../../workflows.md), [`documentation/commands.md`](../../commands.md), [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md), and the existing SPA stack in [`AGENTS.md`](../../../AGENTS.md) (**Vite**, **React**, **TypeScript**, **TanStack Query**, **React Hook Form** + **Zod**, **Tailwind**). **API contracts** are documented with **drf-spectacular** and consumed in the SPA via **OpenAPI-derived types** (and optional Zod layers — see §2.4).

**Current frontend baseline (starting point):** authenticated **login** and **`/me`** bootstrap in [`frontend/src/App.tsx`](../../../frontend/src/App.tsx), [`frontend/src/context/AuthContext.tsx`](../../../frontend/src/context/AuthContext.tsx), [`frontend/src/api/client.ts`](../../../frontend/src/api/client.ts); [`HouseholdsPanel`](../../../frontend/src/components/HouseholdsPanel.tsx) for listing/creating households and setting primary; [`InvitePage`](../../../frontend/src/pages/InvitePage.tsx) for token acceptance. Phase 7 fills in the **meal-planning** surfaces and polishes the **auth / household shell**.

## Goal

Deliver a **cohesive web app** so members can complete the core journeys in [`documentation/workflows.md`](../../workflows.md) without using raw API calls: **household context** (primary + switcher), **repertoire** (dishes and recipes, remove with confirmation when referenced), **schedule** (add/remove meals by date and mealtime), **menus** (build, edit, apply with overwrite choice), **shopping lists** (create, edit lines with **merge** awareness, **import from schedule** date range), and **invitations** (owner sends invite from the app; accept path already exists). **In scope:** expose an accurate **OpenAPI 3** schema from Django (**drf-spectacular**), regenerate **frontend types** (and optionally Zod or fetch clients) from that schema so UI code stays aligned with DRF.

**Non-goals for this phase:** production hardening (**Phase 8**), inventory/nutrition/budgeting (out of product scope), native mobile apps, real-time multi-tab sync.

## Exit criteria

The phase is complete when:

1. **App shell:** After sign-in, the user sees a **consistent layout** (nav or sidebar) with routes for the slices below; **primary household** is obvious and **switchable** without losing auth; logout works.
2. **Household scope:** All data-fetching and mutations use the **selected household id** (from `me.primary_household_id` or explicit user choice), matching API paths under `/api/v1/households/<uuid>/…`. **404** on household routes is treated as “not a member” (same semantics as backend).
3. **Auth shell:** **Register** and **login** are available in the UI (register may remain minimal if product accepts API-only registration in dev). **401** handling: single refresh + retry remains correct (`credentials: 'include'` on auth and mutating calls).
4. **Repertoire:** List dishes; open dish **detail** with **recipe** (method, URL, lines); add/rename dish; add/edit/delete **recipe items** with validation (positive quantity when present); **remove dish** with **two-step confirmation** when API returns `remove_dish_confirmation_required`, then retry with `confirm_strip_menu_and_schedule: true` on confirm.
5. **Schedule:** **Read** schedule for a date range (reuse backend ordering: by date, then mealtime order per `AGENTS.md`); **add meal** with date, mealtime, dish name (surface duplicate-dish error text from API); **remove dish** from a meal with empty meal/day cleanup reflected on refetch.
6. **Menus:** List menus; **create** with name + day graph; **detail** with edit (name, days, meals, dish pickers by **dish id**); **apply** with `start_date` and **overwrite** modal when API returns `apply_menu_range_not_empty`.
7. **Shopping lists:** List lists; **create** / **rename** / **delete**; **detail** with items; **add item** (optional quantity defaults to **1** in API — show that in UX); **edit** / **delete** lines; optional **toast or inline notice** when a save **merged** into an existing line (client can infer from refetch or document backend behaviour — if merge is silent, show copy like “Updated list” after mutation). **Import from schedule:** date pickers for inclusive range, submit to `import-schedule`, handle **400** validation (range cap, inverted dates).
8. **Invitations (owner):** From a **household detail** or settings area, owner can **invite by email**; show **409** duplicate pending invite clearly; link to mail/console in dev is optional UX note.
9. **Leave household / primary prompt:** Implement **`POST .../leave/`** including **successor** selection when owner with other members; handle **`primary_household_selection_required`** in response by routing user to primary picker (see [`AGENTS.md`](../../../AGENTS.md) Phase 2).
10. **OpenAPI pipeline:** **Backend:** `drf-spectacular` installed and wired (`SPECTACULAR_SETTINGS`, schema view or static export); serializers/views annotated or extended so the schema reflects real request/response bodies, auth (**Bearer JWT** + cookie refresh where applicable), and stable **error** shapes where the API uses structured codes. **Frontend:** a documented **`npm` script** (or CI step) that downloads or reads the schema and runs **codegen** (e.g. **openapi-typescript**, **@hey-api/openapi-ts**, or **openapi-zod-client**) into a **checked-in or generated** directory under `frontend/`; new UI code uses generated types for API payloads; **no hand-maintained duplicate** request/response types unless codegen gaps are documented and minimized.
11. **Quality:** **React Hook Form** validation can **reuse** generated Zod (if using a Zod-emitting generator) or **wrap** generated TypeScript types with small Zod refinements where the spec is loose; no stray `any` in new code; **consistent Tailwind** patterns with existing screens; basic **loading and error** states on all main queries and mutations.

## Out of scope for Phase 7

- **Phase 8** items: rate limiting, observability stack, deployment runbooks, DB index audits.
- **Rich calendar widgets** — a **list-by-date** schedule is acceptable; swap to a calendar component later if desired.
- **Offline mode**, **push notifications**, **print styles** for shopping lists.
- **End-to-end test suite** in CI — optional follow-up; manual smoke checklist is enough for exit unless the team mandates Playwright.

---

## 1. Product recap (UX must-haves)

Re-read [`documentation/workflows.md`](../../workflows.md) for step-by-step behaviour.

| Journey | UX anchor |
| --- | --- |
| Repertoire | Empty recipe allowed; ingredient names create ingredients; remove dish warns when on menu/schedule. |
| Schedule | Dish name resolves or creates dish; duplicate on same meal → show **exact** server message (`'<dish-name> has already been added'`). |
| Menus | Applying a menu may require **overwrite** confirmation when range has meals. |
| Shopping lists | Merge on same name + unit bucket; import is a **snapshot** — explain that changing the schedule later does not change the list. |
| Membership | Leave flows and primary selection per [`documentation/domain-definition.md`](../../domain-definition.md) §*Household ownership* / user stories. |

---

## 2. Technical foundations (do first)

### 2.1 Routing and layout

Introduce **React Router** routes beyond `/` and `/invite` (if not already structured for scale): e.g. `/`, `/invite`, `/households`, `/households/:householdId/repertoire`, `/households/:householdId/schedule`, `/households/:householdId/menus`, `/households/:householdId/shopping-lists`, `/households/:householdId/shopping-lists/:listId`.

**Recommendation:** nest routes under a **layout** that requires `me` and provides **HouseholdContext** (selected `householdId`, set from URL param or primary).

### 2.2 API client and query keys

Extend [`frontend/src/api/client.ts`](../../../frontend/src/api/client.ts) with typed helpers or thin wrappers per resource. Use **TanStack Query** `queryKey` conventions that always include **`householdId`** where scoped: e.g. `['schedule', householdId, start, end]`.

**Mutations:** on success, **invalidate** overlapping queries (schedule + shopping list detail after import; dish list after remove; etc.).

### 2.3 Forms and validation

**React Hook Form** + **Zod** for all write forms (unless the chosen codegen emits Zod-only schemas you standardise on). Prefer field names that match **OpenAPI** property names. Map **400** / **409** responses to field-level or banner errors using stable `code` fields when present (`duplicate_dish_name`, `apply_menu_range_not_empty`, `remove_dish_confirmation_required`, `invalid_quantity`, etc.) — extend **spectacular** `OpenApiExample` / response serializers if the schema should document these envelopes.

### 2.4 OpenAPI and codegen (backend + frontend)

**Backend (Django / DRF):**

- Add **`drf-spectacular`** to the backend dependencies; register **`SpectacularAPIView`** / **`SpectacularSwaggerView`** (and optionally **Redoc**) under a path such as `/api/schema/` and `/api/docs/` (exact paths documented in [`AGENTS.md`](../../../AGENTS.md) once stable).
- Configure **`SPECTACULAR_SETTINGS`**: API title/version, server list for local dev, **`AUTHENTICATION_EXTENSIONS`** or explicit security schemes for **JWT Bearer**; document that **refresh** uses an **httpOnly** cookie (may appear as “no input” in OpenAPI — use `description` so client authors understand).
- Close gaps incrementally: `@extend_schema` on non-obvious actions (`apply`, `import-schedule`, `remove` with confirmation body); ensure **pagination** and **list** schemas match actual responses; add **`pytest`** smoke that the schema **generates without exception** (optional: assert critical paths exist).

**Frontend:**

- Add a **codegen** devDependency and script, e.g. `npm run codegen:api`, that:
  - Fetches `openapi.json` from a running backend **or** reads a committed **`openapi.json` / `schema.yaml`** produced in CI or `manage.py spectacular` (pick one workflow and document it).
  - Writes TypeScript types (and optionally Zod + fetch wrappers) into e.g. `frontend/src/api/generated/` (gitignore **or** commit — team choice; committing reduces “works on my machine” drift if CI verifies regen matches).
- **CI:** optional job: regenerate and **fail** if `git diff` is non-empty, or run codegen after backend schema export in a single pipeline stage.

**Contract workflow:** When DRF serializers or view shapes change, update spectacular annotations if needed, regenerate client types, then fix TypeScript compile errors — treating codegen output as the **single source of truth** for wire types.

### 2.5 Household switcher and primary

- **Switcher:** updates URL to another household’s routes **or** uses a single `/me` workspace with persisted `selectedHouseholdId` in context (URL param is easier for deep links).
- **Primary:** reuse `PATCH /api/v1/me/`; show badge or subtitle “Primary household” when `householdId === me.primary_household_id`.

---

## 3. Slice specifications

### 3.1 Auth shell (incremental)

| Item | Notes |
| --- | --- |
| Register | Optional page calling `POST .../auth/register/`; on success, same session bootstrap as login (access in memory + refresh cookie). |
| Login | Already present — extract to `pages/LoginPage.tsx` when routing grows. |
| Logout | Clear access token; call logout endpoint; redirect to login. |

### 3.2 Households hub

Elevate [`HouseholdsPanel`](../../../frontend/src/components/HouseholdsPanel.tsx) into a **household list + detail** entry point: create household, set primary, navigate to planning routes. **Owner-only** affordances: invite form, link to members.

### 3.3 Repertoire UI

- **List:** `GET .../dishes/` — search/filter optional.
- **Detail:** `GET .../dishes/:id/` — show nested recipe; forms for rename, method/URL (`PATCH .../recipe/`), lines (`POST .../recipe-items/`, `PATCH/DELETE .../recipe-items/:id/`).
- **Remove:** `POST .../remove/` — if **409** with confirmation flag, show modal summarising impact; on confirm, resubmit with `confirm_strip_menu_and_schedule: true`.

### 3.4 Schedule UI

- **Query params** or local state for `start_date` / `end_date` (respect **366-day** cap client-side to match API).
- **Render** nested `days → meals → dishes`.
- **Add meal** form: date, mealtime string, dish name → `POST .../schedule/meals/`.
- **Remove:** `DELETE .../schedule/meals/:mealId/dishes/:dishId/`.

### 3.5 Menus UI

- **List:** `GET .../menus/`.
- **Create:** `POST .../menus/` with `days[].meals[].mealtime` and `dish_ids`.
- **Edit:** `GET` + `PATCH` full or partial; **reorder days** by sending `days` in new order per [`AGENTS.md`](../../../AGENTS.md).
- **Apply:** `POST .../menus/:id/apply/` — on **409** `apply_menu_range_not_empty`, modal: cancel vs submit with `overwrite_existing: true`.

### 3.6 Shopping lists UI

- **List:** `GET .../shopping-lists/`.
- **Detail:** `GET .../shopping-lists/:id/` with items ordered as API (by `id` / creation order per Phase 6).
- **CRUD:** create list; rename; delete; add item; patch item; delete item.
- **Merge feedback:** After add/patch/import, if the list line count drops or quantities jump, optional short message (“Items combined when name and unit match”) — **at minimum**, document merge behaviour in a **help** line near import.
- **Import:** `POST .../import-schedule/` with inclusive ISO dates; remind users repeat import **adds again** (non-idempotent).

### 3.7 Invitations

- **Accept:** keep [`InvitePage`](../../../frontend/src/pages/InvitePage.tsx) aligned with `POST .../invitations/accept/`.
- **Send:** owner-only `POST .../households/:id/invitations/` from household UI; display friendly errors for **409** duplicate pending invite.

---

## 4. Accessibility and polish (lightweight bar)

- **Focus management** on modals (confirm remove dish, overwrite menu apply).
- **aria-live** or role="alert" for mutation errors (pattern already started on login).
- **Keyboard** usable forms and destructive actions confirmation.

---

## 5. Suggested implementation order

| Step | Work |
| --- | --- |
| 1 | **drf-spectacular** + schema/docs URLs + minimal **`SPECTACULAR_SETTINGS`**; fix worst schema gaps on high-traffic endpoints. |
| 2 | Frontend **OpenAPI codegen** script + generated types directory; migrate **`client.ts`** / first resource to generated types. |
| 3 | Router + authenticated layout + **HouseholdContext** (selected id, sync from URL). |
| 4 | Households hub polish + **leave household** + **primary selection** prompt paths. |
| 5 | **Repertoire** list/detail/recipe/remove flow. |
| 6 | **Schedule** read + add + remove. |
| 7 | **Menus** list/create/edit + **apply** with overwrite modal. |
| 8 | **Shopping lists** full CRUD + **import** + user-facing merge/snapshot copy. |
| 9 | **Owner invite** from household UI; tighten empty/loading states globally. |
| 10 | Optional **register** page; document schema URL + `npm run codegen:api` in **`AGENTS.md`**. |

---

## 6. Verification checklist

- [ ] **`GET` OpenAPI schema** succeeds; Swagger/Redoc loads for local dev; documented path in **`AGENTS.md`**.
- [ ] **`npm run codegen:api`** (or equivalent) completes against the canonical schema; TypeScript build passes with generated types in use.
- [ ] Unauthenticated users cannot access household routes; refresh cookie flow still works with Vite origin + `VITE_API_BASE_URL` alignment.
- [ ] Switching households changes data without stale cache (query keys include `householdId`).
- [ ] Remove dish confirmation path hits API twice as specified.
- [ ] Menu apply shows overwrite path only when API returns **409** `apply_menu_range_not_empty`.
- [ ] Schedule duplicate dish error shows server detail message.
- [ ] Shopping import respects inclusive dates; handles **400** on bad range.
- [ ] Owner invite and accept flow works with console email in dev.
- [ ] Leave-as-owner with successor succeeds; primary prompt appears when API indicates selection required.

---

## 7. Handoff to Phase 8

**Phase 8 — Hardening and operations:** production `DEBUG=False`, cookie `Secure`/`SameSite`, rate limiting, indexes, observability, deployment and migration runbooks — see [`documentation/implementation-plan.md`](../../implementation-plan.md) Phase 8 table. Frontend should not block Phase 8; ensure **no secrets** in the built SPA and document **`VITE_*`** expectations for each environment.

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../../implementation-plan.md) (Phase 7 table and dependency diagram).
- **drf-spectacular:** [documentation](https://drf-spectacular.readthedocs.io/).
- Prerequisites: [`documentation/implementation-plan/phase-6/phase-6.md`](../phase-6/phase-6.md) (shopping list API and import semantics), [`documentation/implementation-plan/phase-5.md`](../phase-5.md) (menus apply), [`documentation/implementation-plan/phase-4/phase-4.md`](../phase-4/phase-4.md) (schedule), [`documentation/implementation-plan/phase-3/phase-3.md`](../phase-3/phase-3.md) (repertoire).
- API runbook: [`AGENTS.md`](../../../AGENTS.md).
- Product: [`documentation/domain-definition.md`](../../domain-definition.md), [`documentation/workflows.md`](../../workflows.md), [`documentation/commands.md`](../../commands.md).
- Aggregates: [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md).
