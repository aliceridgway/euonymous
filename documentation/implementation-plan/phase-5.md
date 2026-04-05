# Phase 5 — Menus

This document expands **Phase 5** from [`documentation/implementation-plan.md`](../implementation-plan.md) into an actionable sequence. It assumes **Phase 3** ([`phase-3/phase-3.md`](../phase-3/phase-3.md)) and **Phase 4** ([`phase-4/phase-4.md`](../phase-4/phase-4.md)) are complete: household-scoped **dishes** (soft-delete, repertoire), **`RemoveDish`** with **`ScheduleDishReferencesPort`** wired to real schedule data, and **`MenuDishReferencesPort`** still on the **Phase 3 stub** until this phase replaces it.

It aligns with [`documentation/domain-definition.md`](../domain-definition.md) (*Menus*, *Meals*, business rules and user stories), [`documentation/commands.md`](../commands.md) (*Menus* commands), [`documentation/workflows.md`](../workflows.md) (*Menus* flows), [`documentation/aggregate-boundaries.md`](../aggregate-boundaries.md) §5 (Menu root, cross-aggregate apply), [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md), and [`AGENTS.md`](../../AGENTS.md).

## Goal

Deliver **household menus**: named **menu** blueprints with **N** ordered **menu days** (sequence index, not calendar dates), each day holding **meals** that mirror the **schedule meal** shape (**mealtime** + **dish references** by id, stable ordering, no duplicate dish per meal). Implement **`CreateMenu`**, **`UpdateMenu`** (rename, resize *N*, add/remove/reorder days and meals), and **`ApplyMenuToSchedule`** (copy blueprint onto **`start_date` .. `start_date + N - 1`**, with **overwrite vs cancel** when the range already has scheduled meals). Replace **`NoOpMenuDishReferencesPort`** with a real adapter so **`RemoveDish`** detects menu usage and **strips** menu links in the same transaction as soft-delete when confirmed.

**Product rule:** Updating a menu **never** mutates the schedule, even if that menu was applied earlier ([`documentation/domain-definition.md`](../domain-definition.md) — *Menus* / user stories).

## Exit criteria

The phase is complete when:

1. **Persistence:** `Menu` (household, name), `MenuDay` (menu FK, **sequence position** for ordering), **menu meals** and **menu meal–dish** links mirroring Phase 4 schedule constraints: **unique mealtime per menu day** (same normalisation policy as schedule — e.g. case-insensitive), **unique (meal, dish)**; optional **`position`** on dish links for stable ordering. **Indexes** on `(household_id, …)` as needed for list/detail queries.
2. **Invariants (DB + use cases):** At least one **MenuDay** on create/update save; each **MenuDay** has at least one **Meal**; no duplicate **mealtime** on the same menu day; same **dish** at most once per menu meal; all **`dish_id`** values belong to the **household** and are **active** (not soft-deleted) when writing or when **applying** (define behaviour for stale ids on apply — see §4.3).
3. **`CreateMenu`:** Persists menu + *N* ordered days + meal structure per [`documentation/commands.md`](../commands.md) (meals use **`dish_id`** lists, not dish-name resolution — unlike **`ScheduleMeal`**).
4. **`UpdateMenu`:** Rename, change **`day_count`**, reorder days, add/remove meals; same invariants as create; **no writes** to **schedule**.
5. **`ApplyMenuToSchedule`:** Inclusive calendar range **`start_date` .. `start_date + day_count - 1`**. If any **scheduled meals** exist in that range and **`overwrite_existing`** is **false** → reject with a stable error (**409** or domain-aligned code) **without** mutating schedule or menu. If **true** or range is empty of meals: **delete** existing scheduled content in that range (same **empty meal / empty day** collapse rules as Phase 4), then for each menu day index *i* copy meals to calendar date **`start_date + i`** (reuse **`ScheduleRepositoryPort.attach_dish_to_day_meal`** or an internal batch helper so **dish-by-name** rules are **not** re-invoked — blueprint uses **ids** only).
6. **`MenuDishReferencesPort`:** Real implementation: **`has_references`** / **`strip_references`** over menu meal–dish rows for the household. **`strip_references`** removes the dish from every menu meal; **cascade** delete **empty** menu meals and **empty** menu days. If stripping leaves a **Menu** with **no** menu days, **delete the menu** (or document an alternative that preserves a valid aggregate — prefer **delete menu** to avoid violating “at least one MenuDay”).
7. **Read/write API:** Authenticated **members** only; non-members **404** (match Phase 3–4). List/detail menus with nested **days → meals → dishes** (ids + names for display); omit **soft-deleted** dish names if links are impossible by construction.
8. **Tests:** `pytest` covers create/update invariants, apply with/without overwrite, conflict path, non-member access, **`RemoveDish`** with menu references + confirm using **real** menu data (supplement stub-based tests). Factory Boy factories for menu graphs composed with `Household` / `Dish`.
9. **Documentation:** Update [`AGENTS.md`](../../AGENTS.md) with menu routes and apply semantics. Add [`documentation/CHANGELOG.md`](../CHANGELOG.md) when documentation files change.

## Out of scope for Phase 5

- **Shopping lists** and **import from schedule** (Phase 6).
- **Full menu UI** (Phase 7); optional thin API verification only.
- **Tracking** whether a menu was “ever applied” (not required by domain for correctness; optional metadata if product wants UX hints).
- **OpenAPI / drf-spectacular** (optional anytime).

---

## 1. Domain recap (authoritative rules)

Re-read [`documentation/domain-definition.md`](../domain-definition.md) (*Menus*, *Meals*, *Business rules — Menus*) and [`documentation/aggregate-boundaries.md`](../aggregate-boundaries.md) §5.

- A **menu** is a **blueprint**; **MenuDay** is a **sequence step** (day 1..*N*), not a calendar date.
- **Meal** structure **matches schedule**: mealtime + dish references; **same dish** cannot appear twice in one meal.
- **Apply menu:** Existing scheduled meals in the apply range are **replaced** when the user confirms **overwrite**; otherwise **cancel** / reject ([`documentation/workflows.md`](../workflows.md) — *Apply menu to schedule*).
- **After apply:** Editing the **menu** does **not** change the **schedule**.

---

## 2. Modeling notes

### 2.1 Naming and schema

Use **distinct** ORM names from schedule to avoid confusion (schedule already uses `ScheduledDay`, `ScheduledMeal`, `ScheduledMealDish`).

| Concept | Suggested ORM name | Notes |
| --- | --- | --- |
| Menu blueprint | `Menu` | FK `household`; `name`. |
| Step in sequence | `MenuDay` | FK `menu`; **`position`** (`PositiveIntegerField`) **unique per menu** — reorder by updating positions (or use a separate `order` field + normalisation step). |
| Meal slot on a menu day | `MenuMeal` | FK `menu_day`; `mealtime` — **`UniqueConstraint(Lower("mealtime"), "menu_day")`** matching Phase 4. |
| Dish on a menu meal | `MenuMealDish` | FKs to `MenuMeal` and `Dish`; **`UniqueConstraint(meal, dish)`**; optional **`position`** for ordering. |

**Soft-deleted dishes:** Menu rows reference **dish id**. **Writes** (create/update menu, apply) should require **active** dishes. **Reads** should omit deleted dishes from nested JSON if links can exist historically — prefer **validation on write** so apply fails fast if a blueprint references a deleted dish.

### 2.2 Mealtime values

**Reuse** Phase 4 policy: same normalisation (trim; case-insensitive uniqueness per parent meal/day).

### 2.3 Menu day reorder

[`documentation/commands.md`](../commands.md) and user stories require **reorder days**. Options: (a) PATCH sends full ordered list of `menu_day_id` or indices; (b) dedicated `POST .../menus/{id}/reorder/` with ordered ids. **Pick one** and document in `AGENTS.md`.

### 2.4 Changing *N* (`day_count`)

Shrinking *N*: remove **trailing** menu days (after reorder semantics) or require explicit payload listing which days survive — **document** to avoid accidental data loss. Growing *N*: new days must gain at least one meal **before** the update transaction commits (or create days in a draft state — **simpler** to require full valid structure in one request per **`UpdateMenu`**).

### 2.5 Transaction boundaries

**`CreateMenu`**, **`UpdateMenu`**, **`ApplyMenuToSchedule`**, and **`strip_references`** (with **`RemoveDish`**) each run in **`transaction.atomic()`**. **`ApplyMenuToSchedule`** should **clear range** and **copy** in **one** transaction to avoid half-written weeks.

---

## 3. Infrastructure (ORM)

Place models in **`meal_planning.infrastructure.orm`** (same pattern as prior phases).

1. Add models and **migrations** (Postgres).
2. **Admin:** register for local debugging.
3. **Managers/querysets:** prefetch **menu → days → meals → dishes** for detail endpoints; index `(menu_id, position)` on `MenuDay`.

---

## 4. Application layer

### 4.1 Command mapping

| Command | Notes |
| --- | --- |
| `CreateMenu` | Verify membership; validate *N* ≥ 1; each day has ≥ 1 meal; mealtime + dish rules; all dishes **active** + household-scoped. |
| `UpdateMenu` | Load menu by id + household; apply same invariants; support rename, **day_count**, structure patch/replace, **reorder**. |
| `ApplyMenuToSchedule` | Load menu; compute date range; if **`overwrite_existing`** false and **`schedule_has_meals_in_range`** → **`ApplyMenuConflict`** (or similar); else **`clear_schedule_range`** then for each `(menu_day_i, date_i)` copy meals using **dish ids** (batch **attach** to day/mealtime — create `ScheduledDay` / `ScheduledMeal` as needed). |

### 4.2 Schedule port extensions

Extend **`ScheduleRepositoryPort`** (or add a small **`ScheduleBulkPort`**) with capabilities **`ApplyMenuToSchedule`** needs, for example:

- **`scheduled_meals_exist_in_range`** / **`has_meals_in_range`** — conflict check.
- **`clear_schedule_in_range`** — delete all scheduled meals (and thus days) for **household** between **start_date** and **end_date** inclusive, reusing the same **collapse** logic as **`remove_dish_from_scheduled_meal`** / strip (centralise in **`DjangoScheduleRepository`** to avoid drift).

**Do not** duplicate cascade rules in the menu use case — call into schedule-owned code.

### 4.3 Stale dish ids on apply

If a **MenuMealDish** points at a **soft-deleted** dish, **`ApplyMenuToSchedule`** should **fail** with a clear error (e.g. **400** / **409** + code) so the user updates the menu first. Alternatively, **skip** deleted dishes — **worse UX**; **prefer fail-fast**.

### 4.4 `MenuDishReferencesPort` implementation

Add **`DjangoMenuDishReferencesPort`** (e.g. under **`infrastructure/repositories/`**):

- **`has_references`:** exists **`MenuMealDish`** for **`dish_id`** via menus in **`household_id`**.
- **`strip_references`:** for each link, delete link; **cascade** empty **`MenuMeal`**, empty **`MenuDay`**; if no **`MenuDay`** left, **delete `Menu`**.

Wire into **`dish_views`** (replace **`NoOpMenuDishReferencesPort`**) in the same way as the schedule port.

### 4.5 Repository port(s)

Define **`MenuRepositoryPort`** (or split read/write) in **`application/ports`** with methods the use cases need; implement **`DjangoMenuRepository`**. Keeps **`CreateMenu`/`UpdateMenu`** testable with fakes.

### 4.6 Domain errors

Add stable exceptions / codes for: invalid menu structure, duplicate mealtime on menu day, duplicate dish on menu meal, dish not in household / inactive, apply conflict (meals in range, overwrite false), menu not found. Map in DRF consistently with existing **`domain_errors`** patterns.

---

## 5. API surface (interfaces layer)

All routes: **authentication** + **household membership** (reuse Phase 2–4 patterns).

### 5.1 Suggested routes (illustrative)

Adjust paths to match existing `/api/v1/households/{household_id}/…` style.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/households/{household_id}/menus/` | List menus (summary: id, name, day_count). |
| `POST` | `/api/v1/households/{household_id}/menus/` | **`CreateMenu`** — body aligns with commands doc (name, day_count, nested days/meals/`dish_id`s). |
| `GET` | `/api/v1/households/{household_id}/menus/{menu_id}/` | Detail with nested structure. |
| `PATCH` | `/api/v1/households/{household_id}/menus/{menu_id}/` | **`UpdateMenu`** — partial or full structure per chosen contract. |
| `DELETE` | `/api/v1/households/{household_id}/menus/{menu_id}/` | Optional: delete menu blueprint (product decision; domain does not mandate delete story — **omit** if not needed for v1). |
| `POST` | `/api/v1/households/{household_id}/menus/{menu_id}/apply/` | **`ApplyMenuToSchedule`** — body: `start_date`, `overwrite_existing` (boolean). |

**Apply response:** **204** on success, or **200** with a small summary if useful for the SPA.

### 5.2 Serializers and responses

- **Read:** Mirror schedule read shape where helpful: **days** ordered by **`position`**, **meals** with **mealtime** ordering policy **matching** `GET .../schedule/` (document if identical: e.g. lowercase label, then mealtime, then id).
- **Write:** Validate **dish_id** belongs to household and **not** soft-deleted.

### 5.3 Open questions to close in implementation

- **PATCH vs PUT** for **`UpdateMenu`** (full replace vs merge).
- **409** code name for apply conflict (e.g. `apply_menu_range_not_empty`).
- Whether **DELETE menu** is in v1 API.

---

## 6. Testing

### 6.1 Factories

Add **`MenuFactory`**, **`MenuDayFactory`**, **`MenuMealFactory`**, helpers for **`MenuMealDish`**, building on **`HouseholdFactory`**, **`DishFactory`**.

### 6.2 API / use-case tests

- Create menu: happy path; reject **day without meals**; reject **duplicate mealtime** on same day; reject **duplicate dish** on same meal; reject **foreign dish id**.
- Update menu: rename; reorder days; change *N*; invalid structure rejected.
- Apply: **empty** range → schedule matches blueprint; **overwrite** true → previous meals in range removed; **overwrite** false with existing meals → **409** (or chosen status), schedule unchanged.
- **`RemoveDish`:** dish only on menu → without confirm **`remove_dish_confirmation_required`**; with confirm → links stripped, menu structure cascades, dish soft-deleted.
- Non-member **404** on menu endpoints.

### 6.3 Ruff

Keep **`ruff check`** and **`ruff format --check`** green.

---

## 7. Frontend (optional in this phase)

Phase 7 owns the **menu builder** and **apply** flow with overwrite modal. Optional: dev-only calls to verify endpoints.

---

## 8. Suggested implementation order

| Step | Task |
| --- | --- |
| 1 | ORM models + migrations + admin (`Menu`, `MenuDay`, `MenuMeal`, `MenuMealDish`); constraints mirroring schedule |
| 2 | `MenuRepositoryPort` + `DjangoMenuRepository` |
| 3 | Use cases: `CreateMenu`, `UpdateMenu` |
| 4 | Extend `ScheduleRepositoryPort` + Django impl: range conflict check + clear range |
| 5 | Use case: `ApplyMenuToSchedule` (orchestration only; delegates to menu + schedule repos) |
| 6 | `DjangoMenuDishReferencesPort`; swap into `RemoveDish` wiring in `dish_views` |
| 7 | DRF menu endpoints + apply action; serializers; `urls.py`; permissions |
| 8 | Factories + API tests + extend `RemoveDish` tests with real menu data |
| 9 | `AGENTS.md`; `CHANGELOG.md` for doc edits |

---

## 9. Verification checklist

- [ ] Migrations apply on Postgres; menu mealtime and meal–dish uniqueness enforced.
- [ ] `CreateMenu` / `UpdateMenu` enforce “each day has ≥ 1 meal” and dish/mealtime rules.
- [ ] `ApplyMenuToSchedule` conflicts when overwrite false; replaces range when overwrite true; copied schedule matches blueprint **by dish id**.
- [ ] Editing menu after apply does not change schedule.
- [ ] `RemoveDish` detects menu usage and strips on confirm; cascade leaves no invalid empty menus (per §4.4 policy).
- [ ] `pytest` green; ruff clean.
- [ ] `AGENTS.md` lists new endpoints.

---

## 10. Handoff to Phase 6

- **Phase 6 (Shopping lists):** **`ImportScheduledMealsToShoppingList`** reads **schedule** + recipe lines; menus do not feed import directly unless product changes — no hard dependency on Phase 5 for Phase 6 beyond shared **household** / **dish** model.

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../implementation-plan.md) (Phase 5 table).
- Previous phase: [`documentation/implementation-plan/phase-4/phase-4.md`](../phase-4/phase-4.md); summary: [`phase-4/summary.md`](../phase-4/summary.md).
- Product: [`documentation/domain-definition.md`](../domain-definition.md), [`documentation/commands.md`](../commands.md), [`documentation/workflows.md`](../workflows.md).
- Aggregates: [`documentation/aggregate-boundaries.md`](../aggregate-boundaries.md).
- Schedule port: `backend/meal_planning/application/ports/schedule_repository.py`.
- Menu stub to replace: `backend/meal_planning/infrastructure/repositories/stub_dish_reference_ports.py` (`NoOpMenuDishReferencesPort`).
- Port contract: `backend/meal_planning/application/ports/dish_references.py` (`MenuDishReferencesPort`).
- Charter: [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md).
- Runbook: [`AGENTS.md`](../../AGENTS.md).
