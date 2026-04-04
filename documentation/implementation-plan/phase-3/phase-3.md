# Phase 3 — Repertoire: ingredients, dishes, and recipes

This document expands **Phase 3** from [`documentation/implementation-plan.md`](../implementation-plan.md) into an actionable sequence. It assumes **Phase 2** is complete ([`phase-2/phase-2.md`](../phase-2/phase-2.md)): `Household`, `Member`, invitations, household-scoped API permissions, and `primary_household` on `User`.

It aligns with [`documentation/domain-definition.md`](../../domain-definition.md) (repertoire rules, user stories under *Repertoire*), [`documentation/commands.md`](../../commands.md) (*Repertoire* commands), [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) (Ingredient and Dish roots, cross-aggregate soft-delete), [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md) (use cases orchestrate; thin serializers/views), and [`AGENTS.md`](../../AGENTS.md).

## Goal

Deliver the **household repertoire**: **ingredients** (unique name per household), **dishes** (unique name per household, **soft-deleted** when removed), each dish’s **recipe** (optional **method**, optional **URL**, zero or more **recipe lines** referencing ingredients with optional **quantity** and **unit**). Expose full **CRUD** via DRF under household membership. Implement **`RemoveDish`** with the **confirmation** contract when the dish is referenced from **menus** or **schedule**, including orchestration hooks so Phases 4–5 can supply real reference stripping without rewriting the repertoire core.

## Exit criteria

The phase is complete when:

1. **Persistence:** `Ingredient` (household, unique name), `Dish` (household, unique name among **non-deleted** dishes, soft-delete flag or timestamp), `Recipe` (1:1 with dish—method and URL fields), `RecipeItem` (recipe FK, ingredient FK, optional quantity, optional unit) exist with migrations and appropriate **unique constraints** / indexes (`(household_id, name)` patterns per parent plan).
2. **Invariants:** Dish names unique per household for **active** repertoire rows; ingredient names unique per household; **positive quantity** when a quantity is present on a recipe line; recipe may have **zero** lines; each line references exactly one ingredient.
3. **Ingredient resolution:** **`AddRecipeItem`** and **`UpdateRecipeItem`** **resolve** an existing ingredient by name or **create** one when the name is new, matching domain user stories.
4. **Use cases:** `CreateDish`, `AddRecipeItem`, `UpdateRecipeItem`, `RemoveRecipeItem`, `SetRecipeMethod`, `SetRecipeUrl`, and `RemoveDish` are implemented in the application layer and invoked from the API, aligned with [`documentation/commands.md`](../../commands.md).
5. **`RemoveDish` orchestration:** When the dish appears on **schedule** or **menu** meals, the API requires an explicit **confirm strip** flag (or equivalent two-step contract); without it, respond without mutating the dish (warning / error payload as you standardize). When confirmed, **remove** those references **then** soft-delete the dish. **Phase 3 note:** Menu and Schedule tables arrive in Phases 4–5—implement this via **ports** (see §4.3) with **stub** adapters returning “no references” until those phases wire real persistence; **unit tests** with **fakes** must prove confirmation and strip behaviour.
6. **API:** Authenticated, household-member-only endpoints for dish list/detail/create/update (name), recipe metadata (method, URL), recipe line CRUD; delete dish with confirmation semantics; list endpoints **exclude** soft-deleted dishes unless you deliberately add an admin/archive query parameter (default: hidden).
7. **Tests:** `pytest` covers happy paths, duplicate name rejection, invalid quantity, confirmation required when (fake) references exist, successful strip + soft-delete when confirmed; Factory Boy factories for `Ingredient`, `Dish`, `Recipe`, `RecipeItem` composed with `Household` / `User` / `Member`.
8. **Documentation:** Update [`AGENTS.md`](../../AGENTS.md) with new routes and any env changes (if none, say so). Add [`documentation/CHANGELOG.md`](../../CHANGELOG.md) entry when documentation files change.

## Out of scope for Phase 3

- **Schedule** and **Menu** aggregates beyond **ports** and stubs for `RemoveDish` (Phases 4–5).
- **Shopping list** and import (Phase 6).
- **Full repertoire UI** (Phase 7); optional minimal API-only verification is enough for exit.
- **Renaming ingredients** as a catalog-wide operation (not required by v1 user stories; recipe lines can point at new ingredients via `UpdateRecipeItem` with a new name).
- **OpenAPI / drf-spectacular** (optional anytime).

---

## 1. Domain recap (authoritative rules)

Re-read [`documentation/domain-definition.md`](../../domain-definition.md) (*Business rules — Repertoire*, *Ingredients*, *User stories — Repertoire*) and [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §2–3.

- **Dish** has a **name** and a **recipe**; the recipe may be empty (no lines, no method, no URL).
- **Dish names** and **ingredient names** are **unique per household** (case-folding and trimming policy: **document one**—e.g. trim whitespace; decide on case-insensitive uniqueness via `Lower()` constraint or application normalization).
- **RecipeItem:** ingredient required; quantity and unit optional; quantity must be **positive** when present (`Quantity` value object in domain doc).
- **Remove dish:** if referenced on **menu** or **schedule**, user sees a **warning**; on **continue**, remove from those structures and **soft-delete** the dish ([`documentation/commands.md`](../../commands.md) — `RemoveDish`).

**Ingredient as its own aggregate:** Per aggregate doc, **Ingredient** is a separate root for household-wide name uniqueness and sharing across dishes. Creation still happens in practice through recipe line commands (`AddRecipeItem` / `UpdateRecipeItem`), not necessarily through a public “create ingredient” endpoint—unless you want a small admin API for data repair.

---

## 2. Modeling notes

### 2.1 Soft delete

Use **`deleted_at`** (nullable `DateTimeField`) or **`is_deleted`** + **`deleted_at`** for audit. Default manager filters **non-deleted**; unfiltered manager for admin or reference stripping. **UniqueConstraint** on dish name should apply only to **non-deleted** rows (partial unique index in PostgreSQL: `WHERE deleted_at IS NULL`), or enforce uniqueness in the use case with explicit checks—**prefer DB constraint** where possible.

**Orphan ingredients:** Recipe lines are deleted with the dish (or cascade). Ingredients that are no longer referenced by any recipe line may remain as rows (acceptable) or be cleaned up in a later housekeeping job—**not required** in Phase 3.

### 2.2 Recipe 1:1 with Dish

Model as **`OneToOneField`** from `Recipe` to `Dish` (or `Dish` → `Recipe`—pick one direction and stick to it). **`CreateDish`** creates **dish + empty recipe** in one transaction.

### 2.3 RecipeItem ordering

Optional **`position`** or **`order`** integer for stable line order in API responses and UI later; set on append and adjust on reorder if you support reorder in Phase 3 (not strictly required by commands doc—**append-only** is enough for v1).

### 2.4 Public identifiers

Use **UUID** primary keys for `Dish`, `Recipe`, `RecipeItem`, `Ingredient` for consistency with `Household` and future menu/schedule APIs.

---

## 3. Infrastructure (ORM)

Place models in **`meal_planning.infrastructure.orm`** alongside existing models.

| Model | Main fields | Constraints / notes |
| --- | --- | --- |
| `Ingredient` | `id`, `household`, `name` | `UniqueConstraint(household, name)` (with same normalization as Dish) |
| `Dish` | `id`, `household`, `name`, `deleted_at` (nullable) | Partial unique on `(household, name)` where not deleted |
| `Recipe` | `id`, `dish` (OneToOne), `method` (TextField, blank), `url` (URLField, blank) | Created with every dish |
| `RecipeItem` | `id`, `recipe`, `ingredient`, `quantity` (nullable `DecimalField`), `unit` (nullable `CharField`) | FK `CASCADE` from recipe; validate quantity in use case |

**Migrations:** additive after Phase 2; run on Postgres.

**Admin:** register new models for local debugging.

---

## 4. Application layer (use cases)

### 4.1 Command mapping

| Command | Notes |
| --- | --- |
| `CreateDish` | Member of household; reject duplicate **active** name; create `Dish` + `Recipe`. |
| `AddRecipeItem` | Resolve `ingredient_name` → `get_or_create`-style in repository with household scope; append line; validate quantity. |
| `UpdateRecipeItem` | Same ingredient resolution when `ingredient_name` changes; update quantity/unit. |
| `RemoveRecipeItem` | Verify line’s dish belongs to household; delete line. |
| `SetRecipeMethod` | Optional clear (`null`/empty). |
| `SetRecipeUrl` | Optional clear; validate URL format at serializer boundary if desired. |
| `RemoveDish` | If references in menu/schedule **and** not confirmed → **reject** (domain error → 400/409 with stable code). If confirmed or no references → call **strip ports** → set `deleted_at`. |

### 4.2 Domain errors

Extend existing patterns (e.g. `DuplicateDishName`, `InvalidQuantity`, `RemoveDishReferencesRequireConfirmation`) in `meal_planning.domain.exceptions` (or equivalent) and map in views to HTTP status + machine-readable `code` for the SPA.

### 4.3 Cross-aggregate ports for `RemoveDish`

Define small **ports** (e.g. `MenuDishReferencesPort`, `ScheduleDishReferencesPort` or a single `DishUsagePort`) that can:

- Report whether the dish id is referenced.
- Remove the dish id from all menu meals and scheduled meals **in the same transaction** as the soft-delete when possible.

**Phase 3 adapters:** no-op or “always empty” until Phase 4–5 implement real SQL. **Tests:** fake adapters that simulate references to enforce confirmation and verify strip calls.

When Phase 4 lands, the schedule adapter **removes** dish from meals and applies **empty meal / empty day** rules there; Phase 5 does the same for menu structures. **Do not** duplicate schedule/menu invariants inside `RemoveDish`—delegate to the same use cases or repositories those phases own, if clean; otherwise invoke dedicated “strip dish id” functions colocated with schedule/menu modules.

---

## 5. API surface (interfaces layer)

All routes require **authentication** and **household membership** (reuse Phase 2 permission patterns: resolve `household_id` from URL, check `Member`).

### 5.1 Suggested routes (illustrative)

Adjust to match existing URL style under `/api/v1/`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/households/{household_id}/dishes/` | List active dishes (pagination optional). |
| `POST` | `/api/v1/households/{household_id}/dishes/` | `CreateDish` (`name`). |
| `GET` | `/api/v1/households/{household_id}/dishes/{dish_id}/` | Detail including recipe summary and lines. |
| `PATCH` | `/api/v1/households/{household_id}/dishes/{dish_id}/` | Update dish `name` (reject duplicate). |
| `DELETE` | `/api/v1/households/{household_id}/dishes/{dish_id}/` | `RemoveDish` (query/body: `confirm_strip_menu_and_schedule`). |
| `PATCH` | `/api/v1/households/{household_id}/dishes/{dish_id}/recipe/` | `SetRecipeMethod` + `SetRecipeUrl` (combined or split—document choice). |
| `POST` | `/api/v1/households/{household_id}/dishes/{dish_id}/recipe-items/` | `AddRecipeItem`. |
| `PATCH` | `/api/v1/households/{household_id}/recipe-items/{recipe_item_id}/` | `UpdateRecipeItem`. |
| `DELETE` | `/api/v1/households/{household_id}/recipe-items/{recipe_item_id}/` | `RemoveRecipeItem`. |

**404 vs 403:** Non-members should not learn resource existence if product prefers **404** for dish detail (match Phase 2 precedent).

**`DELETE` dish:** Prefer **request body** for `confirm_strip_menu_and_schedule` if you standardize JSON `DELETE` bodies; otherwise use **`POST .../dishes/{id}/remove/`** with a body (some clients struggle with DELETE bodies—**document** the chosen contract).

### 5.2 Serializers and responses

- Expose **ingredient id + name** on recipe lines for read; accept **ingredient name** (string) on write for `Add`/`Update` per commands.
- **Decimal** quantities: consistent string/number JSON representation (DRF `DecimalField`).
- Omit or null soft-deleted dishes from list/detail.

### 5.3 Open questions to close in implementation

- **Case sensitivity** of dish and ingredient names for uniqueness.
- **Combined vs split** endpoints for method and URL updates.
- **DELETE vs POST** for confirmed dish removal.

---

## 6. Testing

### 6.1 Factories

Add **`IngredientFactory`**, **`DishFactory`**, **`RecipeFactory`**, **`RecipeItemFactory`** under `backend/tests/factories/`, using **`HouseholdFactory`** / **`MemberFactory`** / **`UserFactory`** as needed.

### 6.2 API tests

- Create dish; duplicate name **409/400**; non-member **403/404**.
- Add recipe item creates new ingredient; second dish line with **same name** reuses ingredient row.
- Update recipe item to new ingredient name creates ingredient.
- Invalid quantity (zero, negative) rejected.
- Remove recipe line; empty recipe allowed.
- Remove dish **without** references: succeeds without confirm flag.
- Remove dish **with** faked menu/schedule references: fails without confirm; succeeds with confirm and verifies port **strip** was called.

### 6.3 Ruff

Keep **`ruff check`** and **`ruff format --check`** green.

---

## 7. Frontend (optional in this phase)

Phase 7 owns the full repertoire UI. If you want a **thin slice** early: dish list + create + recipe editor can consume these endpoints; **delete** flow should surface the **confirmation** payload from the API when references exist.

---

## 8. Suggested implementation order

| Step | Task |
| --- | --- |
| 1 | ORM models + migrations (`Ingredient`, `Dish`, `Recipe`, `RecipeItem`); partial unique indexes; managers for soft delete |
| 2 | Domain value types / validation (positive quantity); domain exceptions |
| 3 | Repositories + ports for dish/recipe/ingredient; **stub** strip ports for menu/schedule |
| 4 | Use cases: `CreateDish`, recipe line CRUD, method/URL |
| 5 | `RemoveDish` with confirmation + fake port tests |
| 6 | DRF views, serializers, URLconf, permissions |
| 7 | Factories + API test matrix |
| 8 | `AGENTS.md` endpoint list; `CHANGELOG.md` if docs touched |

---

## 9. Verification checklist

- [ ] Migrations apply on Postgres; constraints enforce household-scoped uniqueness for active dishes and ingredients.
- [ ] Member can create a dish with only a name; recipe is empty.
- [ ] Recipe lines create or reuse ingredients by name; quantities validated.
- [ ] Method and URL can be set and cleared.
- [ ] Soft-deleted dishes do not appear in default list.
- [ ] `RemoveDish` requires confirmation when (test) references exist; strip + soft-delete when confirmed.
- [ ] `pytest` green; ruff clean.
- [ ] `AGENTS.md` updated.

---

## 10. Handoff to Phase 4 and 5

- **Phase 4 (Schedule):** Implement schedule side of **`ScheduleMeal`** (may call dish creation by name—share repository with `CreateDish` or delegate). Replace **`RemoveDish`** schedule strip stub with real removal obeying empty meal/day rules.
- **Phase 5 (Menus):** Replace menu strip stub; menu meals reference **dish ids** like the schedule.

---

## References

- **Implementation summary:** [`documentation/implementation-plan/phase-3/summary.md`](./summary.md) (what was built vs this plan).
- Parent sequence: [`documentation/implementation-plan.md`](../implementation-plan.md) (Phase 3 table).
- Previous phase: [`documentation/implementation-plan/phase-2/phase-2.md`](../phase-2/phase-2.md).
- Product: [`documentation/domain-definition.md`](../../domain-definition.md), [`documentation/commands.md`](../../commands.md), [`documentation/workflows.md`](../../workflows.md).
- Aggregates: [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md).
- Charter: [`contributing/django-coding-charter.md`](../../contributing/django-coding-charter.md).
- Runbook: [`AGENTS.md`](../../AGENTS.md).
