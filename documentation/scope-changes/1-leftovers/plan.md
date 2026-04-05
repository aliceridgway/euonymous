# Implementation plan: Leftovers (scope change 1)

Authoritative product rules for this change: `brief.md` in this folder. Domain vocabulary and cross-links: `documentation/domain-definition.md`, `documentation/glossary.md`, `documentation/commands.md`, `documentation/workflows.md`.

## Goal

Let households mark a **dish on a meal** as **leftovers** so the same dish can appear on multiple meals without duplicating **recipe** ingredients when **importing** scheduled meals into a **shopping list**. Menus carry the same flag and copy it onto the **schedule** when a menu is **applied**.

## Current implementation (baseline)

- **Schedule:** `ScheduledMeal` + `ScheduledMealDish` junction (`meal_planning.infrastructure.orm`). Dishes are ordered by `position`. There is no per-link metadata beyond ordering.
- **Menus:** `MenuMeal` + `MenuMealDish` junction, same pattern.
- **Add scheduled meal:** API accepts `date`, `mealtime`, `dish_name`; creates/links rows. No PATCH for a scheduled meal-dish row after creation (only DELETE dish from meal).
- **Import from schedule:** Use case expands every scheduled dish occurrence’s **recipe items** into **shopping list items** (merge rules unchanged).

## Target behaviour (summary)

| Area | Behaviour |
| --- | --- |
| Data | Boolean `leftovers` on each **scheduled** and **menu** meal–dish link; default `false`; backfill existing rows to `false`. |
| Add meal (schedule) | Optional `leftovers` in payload; default `false`. |
| Edit meal (schedule) | User can toggle `leftovers` on an existing meal–dish row. **Dish name** and **mealtime** stay read-only for this iteration. |
| Menu create/update | Each dish on a meal can have `leftovers`; PATCH/detail expose it. |
| Apply menu | When copying menu days to calendar days, copy `leftovers` onto new `ScheduledMealDish` rows. |
| Import to shopping list | For each scheduled **dish occurrence**, if `leftovers=true`, **do not** expand that occurrence’s recipe items. |
| UI | Add-meal form: leftovers checkbox. Schedule: badge when leftovers. Menu builders: checkbox per dish. Edit flows to toggle leftovers. |

## 1. Data model and migration

1. Add `leftovers = models.BooleanField(default=False)` to:
   - `ScheduledMealDish`
   - `MenuMealDish`
2. Generate migration; existing rows get `False` via default (no data loss).
3. If the project exposes these fields through domain entities, extend those types and mappers (ORM read/write) accordingly.

## 2. Backend — schedule

1. **POST schedule meal** (existing “add meal” endpoint): extend request body with optional `leftovers` (default `false`). On create of `ScheduledMealDish`, set the field.
2. **GET schedule** (range): include `leftovers` on each dish in the nested structure (e.g. alongside `id`, `name`), consistent with OpenAPI.
3. **New or extended PATCH:** allow updating `leftovers` for a specific scheduled meal–dish link. Options:
   - **Preferred:** `PATCH .../schedule/meal-dishes/<scheduled_meal_dish_id>/` with body `{ "leftovers": true|false }` — stable, avoids ambiguity when the same dish appears only once per meal (still unique by meal+dish today).
   - Alternative: `PATCH .../schedule/meals/<meal_id>/dishes/<dish_id>/` with same body if you want meal+dish routing; align with existing DELETE path style.
4. **Authorization:** same household membership rules as other schedule routes.
5. **Tests:** add meal with `leftovers=true`/`false`; GET reflects value; PATCH toggles; duplicate-dish-on-meal rule unchanged.

## 3. Backend — menus

1. **POST/PATCH menu** payloads: for each dish in `dish_ids` (or structured dish entries), accept optional `leftovers` per dish. If the API uses parallel arrays, document clearly; if it uses objects `{ "dish_id", "leftovers"? }`, prefer that for clarity.
2. **GET menu detail:** return `leftovers` per dish on each meal (match schedule read shape for the dish object where practical).
3. **Apply menu use case:** when creating `ScheduledMealDish` rows from `MenuMealDish`, copy `leftovers`.
4. **Tests:** create/update menu with mixed leftovers; apply and assert scheduled rows have correct flags.

## 4. Backend — shopping list import

1. In `ImportScheduledMealsToShoppingList` (or equivalent), when iterating scheduled dish occurrences, **skip** recipe expansion when `leftovers` is true for that link.
2. **Tests:** schedule same dish twice (one leftovers, one not); import and assert ingredients only once (or only from the non-leftovers occurrence). Edge: all leftovers in range → no lines from those occurrences.

## 5. OpenAPI and contract

1. Run `spectacular` and regenerate `frontend/openapi.json` + `npm run codegen:api` after serializer/view changes.
2. Document new/updated request and response shapes for schedule, menu, and any new PATCH route.

## 6. Frontend

1. **Schedule — add meal:** checkbox “Leftovers” bound to API field; default unchecked.
2. **Schedule — edit:** UI to toggle leftovers on an existing row (modal, inline, or row action — match existing patterns on household schedule page). Do not expose name/mealtime edit in this scope.
3. **Schedule — display:** badge (e.g. “Leftovers”) on rows where `leftovers===true`; ensure contrast and small-screen layout.
4. **Menus — create/edit:** per-dish leftovers checkbox when adding dishes to a meal; load/save with PATCH/POST payloads.
5. **Types:** use generated API types after codegen.

## 7. Ordering and invariants

- `position` and uniqueness (`meal`, `dish`) on junction tables stay as today.
- Soft-deleted dishes: existing read filters apply; leftovers flag is irrelevant once the link is gone.

## 8. Verification checklist

- [ ] Migration applied; old schedule/menu rows show `leftovers=false`.
- [ ] Add meal with leftovers true → GET shows badge data; import skips that occurrence.
- [ ] Add meal with leftovers false → import includes recipe lines as before.
- [ ] PATCH toggles leftovers; import reflects new value on next import (snapshot semantics unchanged).
- [ ] Menu with leftovers → apply → schedule shows correct flags and import behaviour matches.
- [ ] OpenAPI + frontend codegen in sync; no TypeScript regressions on menu/schedule pages.

## 9. Out of scope (per brief)

- Editing **dish name** or **mealtime** on an existing scheduled meal (future work).
- Changing merge rules for shopping lists beyond skipping leftovers occurrences.
- Inventory or “use leftovers” reminders.

## 10. Documentation deliverables (this change)

Domain docs updated: `documentation/domain-definition.md`, `glossary.md`, `commands.md`, `workflows.md`, and `documentation/CHANGELOG.md` (per repo convention).
