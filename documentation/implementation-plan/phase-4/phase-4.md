# Phase 4 — Schedule

This document expands **Phase 4** from [`documentation/implementation-plan.md`](../implementation-plan.md) into an actionable sequence. It assumes **Phase 3** is complete ([`phase-3/phase-3.md`](../phase-3/phase-3.md)): household-scoped **dishes** (with soft-delete), **recipes**, **ingredients**, and **`RemoveDish`** wired to **`ScheduleDishReferencesPort`** / **`MenuDishReferencesPort`** with a **no-op schedule stub** until this phase ships real persistence.

It aligns with [`documentation/domain-definition.md`](../../domain-definition.md) (*Schedule*, *Meals*, *Day* rules and user stories), [`documentation/commands.md`](../../commands.md) (*Schedule* commands), [`documentation/workflows.md`](../../workflows.md) (*Add meal*, *Remove dish from meal*, *View schedule*), [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §4 (Schedule root and cross-aggregate behaviour with Dish), [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md), and [`AGENTS.md`](../../AGENTS.md).

## Goal

Deliver the **household schedule**: **calendar days** that exist only when they have **meals**, each **meal** keyed by **mealtime** with an ordered (or stable) set of **dish references** (repertoire dishes by id). Implement **`ScheduleMeal`** (including **create dish by name** when no active match) and **`RemoveDishFromScheduledMeal`** (with **cascade** removal of empty meals and empty days). Replace **`NoOpScheduleDishReferencesPort`** with a real adapter so **`RemoveDish`** correctly detects schedule references and **strips** them in the same transaction as soft-delete when confirmed.

## Exit criteria

The phase is complete when:

1. **Persistence:** `ScheduledDay` (or equivalent name; **household** + **calendar date**, unique per household+date), `ScheduledMeal` (**day** + **mealtime**, unique per day+mealtime), and a **meal–dish** association (M2M **through** table or explicit join model) storing **dish id** references. **Indexes** on `(household_id, date)` for range queries.
2. **Invariants (DB + use cases):** No two meals on the same day with the same **mealtime**; the **same dish** cannot appear twice on one meal; **days** exist only for dates that still have at least one meal after mutations.
3. **`ScheduleMeal`:** Resolves **dish by name** within the household using the **same name normalisation** as repertoire (trim; case policy **documented and consistent** with Phase 3). If no **active** dish matches, **create** dish + empty recipe (reuse **`CreateDish`** or shared repository helper—**one** code path). Creates **day** / **meal** as needed. If the dish is **already on that meal** → reject with user-visible message **`'<dish-name> has already been added'`** (exact wording per domain story).
4. **`RemoveDishFromScheduledMeal`:** Removes the dish from the meal; if the meal has no dishes left, **delete the meal**; if the day has no meals left, **delete the day**. Rejects if meal or dish not in household scope or dish not on meal.
5. **`RemoveDish` integration:** `ScheduleDishReferencesPort.has_references` / `strip_references` reflect real schedule rows; **`strip_references`** removes the dish from every scheduled meal and applies the **same empty-meal / empty-day** rules as **`RemoveDishFromScheduledMeal`** (shared implementation or single internal “remove dish from schedule graph” routine to avoid drift).
6. **Read API:** Authenticated members can fetch the schedule for a **date range** (inclusive bounds defined in API docs); response groups by **date** then **mealtime** (ordering policy for mealtimes: lexical, explicit order field, or known enum—**pick and document**).
7. **Write API:** Endpoints (or actions) for **`ScheduleMeal`** and **`RemoveDishFromScheduledMeal`** under household scope; non-members get **404** (or match Phase 2–3 precedent).
8. **Tests:** `pytest` covers happy paths, duplicate-dish rejection message, cascade deletes, non-member access, **`RemoveDish`** with schedule references + confirm flow using real schedule data (supplement or replace fake-port-only tests as appropriate). Factory Boy factories for schedule graph composed with `Household` / `Dish`.
9. **Documentation:** Update [`AGENTS.md`](../../AGENTS.md) with schedule routes. Add [`documentation/CHANGELOG.md`](../../CHANGELOG.md) when documentation files change.

## Out of scope for Phase 4

- **Menus** and **`ApplyMenuToSchedule`** (Phase 5); **`MenuDishReferencesPort`** remains a stub until then.
- **Shopping lists** and import from schedule (Phase 6).
- **Full schedule UI** (Phase 7); optional thin API verification only.
- **Recurring meals**, **time-of-day** beyond mealtime label, and **multi-household** schedule views in one request.
- **OpenAPI / drf-spectacular** (optional anytime).

---

## 1. Domain recap (authoritative rules)

Re-read [`documentation/domain-definition.md`](../../domain-definition.md) (*Schedule*, *Meals*, *Day*) and [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §4.

- A **household** has one logical **schedule**; **days** are stored only for dates with meals.
- A **day** has **meals**; each meal has a **mealtime** (value object / string label).
- **Meal** holds **references** to **dishes** by id; no embedded recipe data on the schedule read model beyond what you join for convenience in queries.
- **Adding a meal** by **dish name** may **create** a new **active** dish if none matches—this coordinates **Schedule** and **Dish** aggregates (orchestration in an application service).
- **Removing** the last dish from a meal **deletes** the meal; removing the last meal **deletes** the day.

---

## 2. Modeling notes

### 2.1 Naming and schema

| Concept | Suggested ORM name | Notes |
| --- | --- | --- |
| Calendar day with meals | `ScheduledDay` | `household` FK, `date` (`DateField`, **household-local** interpretation—store **date only**, no timezone math on the server beyond documenting “calendar date in user’s intent”). |
| Meal slot on a day | `ScheduledMeal` | FK to `ScheduledDay`, `mealtime` (`CharField` or constrained choices). **`UniqueConstraint(day, mealtime)`**. |
| Dish on a meal | `ScheduledMealDish` (through) | FKs to `ScheduledMeal` and `Dish`; **`UniqueConstraint(meal, dish)`** to enforce “no duplicate dish in one meal” at DB level **in addition** to use-case checks. Optional **`position`** for stable ordering in API/UI. |

**Soft-deleted dishes:** Schedule rows reference **dish id**. Policy to document: either **forbid** scheduling soft-deleted dishes (only active names in `ScheduleMeal`), and **strip** on soft-delete (already required); optional **DB FK** may still point at soft-deleted rows until stripped—**do not** expose deleted dishes in schedule **read** responses (filter active dishes or omit broken links if any).

### 2.2 Mealtime values

Domain examples: “Breakfast”, “Dinner”. Options: **free string** (normalised trim) with optional **suggested constants** in the API docs, or **enum** in code + OpenAPI later. **Do not** allow two meals on the same day with the same normalised mealtime.

### 2.3 Transaction boundaries

`ScheduleMeal` and `RemoveDishFromScheduledMeal` should each run in **one database transaction** (dish create + day/meal/link, or strip + meal/day cleanup). **`RemoveDish`** already orchestrates strip + soft-delete—ensure the Django adapter participates in the **same** `atomic()` block as the repertoire repository when the view/use-case wraps the operation.

---

## 3. Infrastructure (ORM)

Place models in **`meal_planning.infrastructure.orm`** (same pattern as Phase 2–3).

1. Add models and **migrations** (Postgres).
2. **Admin:** register for local debugging.
3. **Managers/querysets:** helpers for “days in date range for household” and prefetch meals + dishes for list endpoints.

---

## 4. Application layer

### 4.1 Command mapping

| Command | Notes |
| --- | --- |
| `ScheduleMeal` | Verify membership; normalise `dish_name`; **get or create active `Dish`** (shared with repertoire); **get or create** `ScheduledDay` for `date`; **get or create** `ScheduledMeal` for `mealtime`; if dish already linked to meal → **`DuplicateDishOnMeal`** (or named exception) with message **`'<dish-name> has already been added'`**; else add link. |
| `RemoveDishFromScheduledMeal` | Resolve meal and dish in household; remove link; if meal has zero dishes, delete meal; if day has zero meals, delete day. |

### 4.2 Port implementation (`ScheduleDishReferencesPort`)

Implement a **Django-backed** adapter (e.g. `DjangoScheduleDishReferencesPort` in `infrastructure/repositories/`) that:

- **`has_references`:** exists join from schedule meals in this household to `dish_id`.
- **`strip_references`:** for every link to that dish, perform the same cleanup as **`RemoveDishFromScheduledMeal`** (delegate to a shared function on the schedule repository).

Wire this adapter into **`RemoveDish`** call sites (replace `NoOpScheduleDishReferencesPort` in `dish_views` or DI composition).

### 4.3 Domain errors

Add stable exceptions / codes for: duplicate dish on meal (message per domain), meal/day not found, dish not on meal, validation on date range for queries. Map in DRF to **400** / **404** / **409** consistently with existing `domain_errors` patterns.

### 4.4 Repository port(s)

Define a **`ScheduleRepository`** (or split read/write ports) in `application/ports` with methods the use cases need; implement **`DjangoScheduleRepository`** with ORM. Keeps orchestration testable with fakes.

---

## 5. API surface (interfaces layer)

All routes: **authentication** + **household membership** (reuse Phase 2 patterns).

### 5.1 Suggested routes (illustrative)

Adjust paths to match existing `/api/v1/households/{household_id}/…` style.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/households/{household_id}/schedule/` | Query params: `start_date`, `end_date` (inclusive). Returns nested **days → meals → dishes** (ids + names for display). |
| `POST` | `/api/v1/households/{household_id}/schedule/meals/` | Body: `date`, `mealtime`, `dish_name`. **`ScheduleMeal`**. |
| `DELETE` | `/api/v1/households/{household_id}/schedule/meals/{meal_id}/dishes/{dish_id}/` | **`RemoveDishFromScheduledMeal`**. |

**Alternatives:** `POST .../schedule/meals/remove/` with body if you prefer not to use `DELETE` with path ids only.

### 5.2 Serializers and responses

- **Read:** Dish id + name per meal line; omit soft-deleted dish names if links are impossible by construction.
- **Write:** Accept **dish name** string for `ScheduleMeal` per commands doc (not only dish id).

### 5.3 Open questions to close in implementation

- **Date range:** inclusive end; max span to prevent abuse (optional).
- **Mealtime ordering** in JSON (alphabetical vs fixed day-part order).
- **404 vs 403** for cross-household ids (match Phase 3 dish routes).

---

## 6. Testing

### 6.1 Factories

Add **`ScheduledDayFactory`**, **`ScheduledMealFactory`**, and helpers for attaching dishes (through model), building on `HouseholdFactory`, `DishFactory`, `MemberFactory`.

### 6.2 API tests

- Schedule meal: creates dish when missing; reuses dish when name matches active.
- Duplicate dish on same meal → **409** (or chosen status) with message containing **`has already been added`** and the dish display name.
- Remove dish from meal with multiple dishes → meal remains.
- Remove last dish → meal removed; remove last meal → day removed.
- GET range returns correct grouping and ordering.
- Non-member **404** on schedule endpoints.
- **`RemoveDish`:** schedule a dish → remove without confirm fails with **`remove_dish_confirmation_required`** (or current code); with confirm succeeds, dish soft-deleted, schedule links gone.

### 6.3 Ruff

Keep **`ruff check`** and **`ruff format --check`** green.

---

## 7. Frontend (optional in this phase)

Phase 7 owns the schedule UI. Optional: a minimal read-only view or dev-only page calling `GET /schedule/`.

---

## 8. Suggested implementation order

| Step | Task |
| --- | --- |
| 1 | ORM models + migrations + admin (`ScheduledDay`, `ScheduledMeal`, through table); constraints |
| 2 | `ScheduleRepository` port + `DjangoScheduleRepository` |
| 3 | Use cases: `ScheduleMeal`, `RemoveDishFromScheduledMeal` (+ shared cleanup helper) |
| 4 | `DjangoScheduleDishReferencesPort`; swap into `RemoveDish` wiring |
| 5 | DRF list + write endpoints, serializers, `urls.py`, permissions |
| 6 | Factories + API tests + extend `RemoveDish` tests with real schedule |
| 7 | `AGENTS.md`; `CHANGELOG.md` for doc edits |

---

## 9. Verification checklist

- [ ] Migrations apply on Postgres; unique constraints for day+mealtime and meal+dish enforced.
- [ ] `ScheduleMeal` creates day/meal/dish as needed; duplicate dish rejected with required message.
- [ ] Removing dishes collapses empty meals and days.
- [ ] Range query returns meals ordered by date then mealtime policy.
- [ ] `RemoveDish` detects schedule usage and strips on confirm; menu stub unchanged.
- [ ] `pytest` green; ruff clean.
- [ ] `AGENTS.md` lists new endpoints.

---

## 10. Handoff to Phase 5 and 6

- **Phase 5 (Menus):** Implement menu persistence and **`MenuDishReferencesPort`**; **`ApplyMenuToSchedule`** will **bulk-write** schedule days in a range—reuse **`ScheduleRepository`** patterns and transaction style from this phase.
- **Phase 6 (Shopping lists):** **`ImportScheduledMealsToShoppingList`** reads schedule + recipe lines; index and query patterns from **`GET schedule`** inform efficient reads.

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../implementation-plan.md) (Phase 4 table).
- Previous phase: [`documentation/implementation-plan/phase-3/phase-3.md`](../phase-3/phase-3.md); summary: [`phase-3/summary.md`](../phase-3/summary.md).
- Product: [`documentation/domain-definition.md`](../../domain-definition.md), [`documentation/commands.md`](../../commands.md), [`documentation/workflows.md`](../../workflows.md).
- Aggregates: [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md).
- Existing port contract: `backend/meal_planning/application/ports/dish_references.py` (`ScheduleDishReferencesPort`).
- Charter: [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md).
- Runbook: [`AGENTS.md`](../../AGENTS.md).
