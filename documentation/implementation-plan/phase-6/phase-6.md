# Phase 6 — Shopping lists

This document expands **Phase 6** from [`documentation/implementation-plan.md`](../../implementation-plan.md) into an actionable sequence. It assumes **Phase 2** ([`phase-2/phase-2.md`](../phase-2/phase-2.md)) through **Phase 5** are complete: household membership, **repertoire** (dishes, recipes, recipe items, ingredients), **schedule** (days/meals/dish links, date-range reads, `ScheduleRepositoryPort`), and **menus** (no direct coupling for import — see §10).

It aligns with [`documentation/domain-definition.md`](../../domain-definition.md) (*Shopping Lists*, *Shopping List Item*, business rules and user stories), [`documentation/commands.md`](../../commands.md) (*Shopping lists* commands), [`documentation/workflows.md`](../../workflows.md) (*Shopping lists* flows), [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §6 (Shopping list root and cross-aggregate import), [`contributing/django-coding-charter.md`](../../../contributing/django-coding-charter.md), and [`AGENTS.md`](../../../AGENTS.md).

## Goal

Deliver **household shopping lists**: a **ShoppingList** aggregate with **ShoppingListItem** lines (name, quantity defaulting to **1** when omitted on manual add, optional unit). Implement manual **create / add / update / remove / delete list**, plus **`ImportScheduledMealsToShoppingList`**, which **snapshots** recipe lines from every **scheduled dish occurrence** in an **inclusive** date range onto a target list, **consolidating** lines that share the same **name + unit** key by **summing quantities**. After import, **no durable link** exists to the schedule; later schedule edits do **not** change the list.

**Product rules (authoritative):** See [`documentation/domain-definition.md`](../../domain-definition.md) §*Shopping Lists* and user stories — merge on add/import for same name+unit; multiple lines with same name but different units allowed; import uses ingredient name and recipe item quantity (default **1** if missing) and unit (omit if missing); consolidate like-for-like across the import batch **and** with **existing** list lines (final list obeys the same merge invariant).

## Exit criteria

The phase is complete when:

1. **Persistence:** `ShoppingList` (household FK, optional human-readable **`name`** for UI if desired, timestamps as per project norms), `ShoppingListItem` (FK list, **`name`**, **`quantity`** required at rest — default **1** on manual add when omitted, **`unit`** optional nullable/blank). **Cascade:** deleting a list deletes its items (`on_delete=CASCADE` from item → list). **Indexes:** `(shopping_list_id)` for item lookups; `(household_id)` on list for listing.
2. **Invariants (application + DB):** Quantity on stored items is always a **positive** number (match `Quantity` domain — reject non-positive on write). **Merge key** for add/import: same **normalised name** + same **unit bucket** (see §2.2). **No** unique constraint on `(list, name, unit)` — duplicates are prevented by **merge behaviour**, not by a hard uniqueness constraint (unless you introduce partial uniques for concurrent safety — optional).
3. **`CreateShoppingList`:** Member-only; creates an empty list; optional display name in payload.
4. **`AddShoppingListItem`:** Trim/normalise **name** per §2.2; default **quantity 1** if omitted; if a line exists with the same merge key → **add** incoming quantity to existing row; else insert new row.
5. **`UpdateShoppingListItem`:** Partial update of name, quantity, unit. If the change would create **two** rows with the same merge key, **merge** into one line (sum quantities, pick stable name — e.g. keep target row’s name or prefer incoming; **document** choice) and delete the other — consistent with domain merge intent. Reject non-positive quantity.
6. **`RemoveShoppingListItem` / `DeleteShoppingList`:** Member-only; verify **household** scope (list/item belongs to household via list); cascade on list delete.
7. **`ImportScheduledMealsToShoppingList`:** Inclusive **`range_start` .. `range_end`**; **`range_start` ≤ `range_end`**; reject empty or invalid ranges. Enumerate **scheduled dish occurrences** in range (same dish may appear multiple times — expand recipe items **per occurrence**). For each **RecipeItem**: shopping line **name** ← **Ingredient.name**; **quantity** ← recipe quantity or **1**; **unit** ← recipe unit or **unset**. Apply **merge** against **current list contents** (including lines added earlier in the same import). **Snapshot:** no FKs from shopping list items to schedule, meals, or dishes. **Soft-deleted dishes:** schedule reads already omit them; if a stale link existed, **skip** or fail — prefer **only active dishes** from schedule read path (same as Phase 4 read policy).
8. **API:** Authenticated **members** only; non-members **404** on household-scoped routes (match Phases 3–5). Document request/response shapes and status codes; stable error **codes** for validation failures where the project uses `domain_errors` patterns.
9. **Tests:** `pytest` covers merge on add, import consolidation (including duplicate dish occurrences, missing recipe quantity/unit), merge of import into pre-existing lines, update-merge behaviour, non-member **404**, invalid date range. Factory Boy factories for `ShoppingList` / `ShoppingListItem` composed with `Household`.
10. **Documentation:** Update [`AGENTS.md`](../../../AGENTS.md) with shopping list routes and import semantics. Add [`documentation/CHANGELOG.md`](../../CHANGELOG.md) when documentation files change.

## Out of scope for Phase 6

- **Rich shopping list UI** (Phase 7); API-first is enough here.
- **Import from menus** directly (menus are not scheduled until applied; import reads **schedule** only unless product changes — see [`documentation/implementation-plan/phase-5.md`](../phase-5.md) §10).
- **Inventory**, **pricing**, **store aisles**, **barcodes**, **sharing lists outside household**.
- **OpenAPI / drf-spectacular** (optional anytime).
- **Undo import** or **versioned snapshots** (not required by domain).

---

## 1. Domain recap (authoritative rules)

Re-read [`documentation/domain-definition.md`](../../domain-definition.md) §*Shopping Lists* and [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §6.

- A **shopping list item** always belongs to exactly one **shopping list**; deleting the list removes all items.
- **Default quantity 1** when the user does not provide a quantity (manual add).
- **Merge:** same **name** + same **unit** → **one** line with **summed** quantities (add and import).
- **Same name, different units** → separate lines.
- **Import:** expands **RecipeItem** rows for each **scheduled** dish **instance** in the range; schedule changes afterward do **not** affect the list.

---

## 2. Modeling notes

### 2.1 Naming and schema

| Concept | Suggested ORM name | Notes |
| --- | --- | --- |
| List container | `ShoppingList` | FK `household`; optional `name` (`CharField`, blank OK); `created_at` / `updated_at` if consistent with other roots. |
| Line | `ShoppingListItem` | FK `shopping_list` CASCADE; `name` (string); `quantity` (`DecimalField`, **positive**); `unit` (`CharField` **null/blank** for “no unit” — mirror `RecipeItem` semantics). Optional **`position`** or rely on `id` / `created_at` for stable ordering in API (**pick one** and document in `AGENTS.md`). |

### 2.2 Merge key semantics

Define explicitly (and test):

- **Name:** **trim** whitespace; empty name → **400** / validation error.
- **Unit bucket:** `NULL` and **empty string** treated as the **same** “no unit” bucket for matching (align with [`documentation/workflows.md`](../../workflows.md) — both absent counts as one combination).
- **Case sensitivity:** Domain does not mandate CI merge for shopping lines. **Recommendation:** **case-sensitive** match on the stored name after trim for Phase 6 (simplest); alternatively normalise with `Lower()` for merge only — if chosen, document and apply consistently on **add**, **update**, and **import** so imported ingredient names behave predictably.

### 2.3 Quantities

Use **Decimal** throughout; merging **adds** decimals. Reject zero or negative quantities on **add** / **update** / **import** (recipe items already restrict invalid quantities at recipe-edit time; import still defends in case of bad data).

### 2.4 Transaction boundaries

Each command (`CreateShoppingList`, `AddShoppingListItem`, `UpdateShoppingListItem`, `RemoveShoppingListItem`, `DeleteShoppingList`, `ImportScheduledMealsToShoppingList`) runs in **`transaction.atomic()`**. **Import** may touch many rows — single transaction keeps consolidation consistent.

---

## 3. Infrastructure (ORM)

Place models in **`meal_planning.infrastructure.orm`** (same pattern as prior phases).

1. Add models and **migrations** (Postgres).
2. **Admin:** register for local debugging.
3. **Querysets:** select/prefetch items for list detail; order items deterministically for `GET`.

---

## 4. Application layer

### 4.1 Command mapping

| Command | Notes |
| --- | --- |
| `CreateShoppingList` | Verify membership; optional `name`; persist empty list. |
| `AddShoppingListItem` | Resolve list by id + household; normalise merge key; merge or insert. |
| `UpdateShoppingListItem` | Resolve item → list → household; apply partial update; **merge** if duplicate key after update. |
| `RemoveShoppingListItem` | Delete row if scoped correctly. |
| `DeleteShoppingList` | Delete list (items cascade). |
| `ImportScheduledMealsToShoppingList` | Validate range; load schedule days in range via **`ScheduleRepositoryPort.list_days_in_range`** (or a dedicated read that preserves **meal** and **dish order** for deterministic expansion); for each **dish id** in traversal order, load **recipe items** (via repository or ORM through **`Dish` → `Recipe` → `RecipeItem` → `Ingredient`**); map to merge operations on the target list. |

### 4.2 Ports and orchestration

Introduce a **`ShoppingListRepositoryPort`** (or split read/write if the charter prefers smaller ports) with operations matching the use cases: create list, get list + items, add/merge line, update line, delete line, delete list, and optionally **`import_lines`** implemented **either** inside the repository **or** in a use case that calls **`ScheduleRepositoryPort`** + dish/recipe loaders.

**Schedule access:** Reuse **`ScheduleRepositoryPort.list_days_in_range(household_id, start_date, end_date)`** — it returns [`ScheduleDayReadDTO`](../../../backend/meal_planning/application/dto/schedule.py) with **meals** and **dishes**. Traverse **days** in **date order**, **meals** in the **same order as the schedule API** (Phase 4: lowercase mealtime, then mealtime, then id), **dishes** in stable order, so import is **deterministic** and debuggable.

**Recipe expansion:** For each **`dish_id`**, load **active** dish + recipe items (exclude **soft-deleted** dishes — should not appear in schedule read). Empty recipe → **no lines** contributed for that occurrence.

**Dish without recipe row:** Phase 3 creates **Recipe** 1:1 with **Dish**; if missing, treat as empty recipe.

### 4.3 Domain errors

Add stable exceptions / codes aligned with existing patterns: list or item not found (**404**), not a member (**404** household routes), invalid quantity (**400**), invalid date range (**400**), optional **409** only if you introduce idempotency keys (not required).

### 4.4 Idempotency

Import is **not** required to be idempotent: calling import twice **adds** quantities again (each call snapshots **current** schedule into the list). Document this in `AGENTS.md` so clients can clear the list or use a fresh list if needed.

---

## 5. API layer (DRF)

Suggested routes (household-scoped, prefix `/api/v1/`):

| Method | Path | Intent |
| --- | --- | --- |
| `GET` | `.../households/<uuid>/shopping-lists/` | List summaries (`id`, `name`, `item_count`, `updated_at` if useful). |
| `POST` | `.../households/<uuid>/shopping-lists/` | Create list; body optional `{ "name" }`. |
| `GET` | `.../households/<uuid>/shopping-lists/<uuid>/` | Detail with nested `items` (`id`, `name`, `quantity`, `unit`). |
| `PATCH` | `.../households/<uuid>/shopping-lists/<uuid>/` | Rename list only (if supported); **do not** bulk-replace items here — keep item edits on item endpoints. |
| `DELETE` | `.../households/<uuid>/shopping-lists/<uuid>/` | `DeleteShoppingList`. |
| `POST` | `.../households/<uuid>/shopping-lists/<uuid>/items/` | `AddShoppingListItem` — `{ "name", "quantity"?, "unit"? }`. |
| `PATCH` | `.../households/<uuid>/shopping-list-items/<uuid>/` | `UpdateShoppingListItem` — align path style with **recipe-items** (`.../recipe-items/<uuid>/`) for consistency. |
| `DELETE` | `.../households/<uuid>/shopping-list-items/<uuid>/` | `RemoveShoppingListItem`. |
| `POST` | `.../households/<uuid>/shopping-lists/<uuid>/import-schedule/` | `ImportScheduledMealsToShoppingList` — `{ "start_date", "end_date" }` ISO dates, inclusive. |

**Permissions:** Same **household member** checks as Phase 3–5 views.

**Date range limits:** Reuse the **366-day** (or project-standard) cap from schedule reads if one exists; otherwise document a reasonable maximum to protect abuse.

---

## 6. Testing strategy

- **Unit / use case:** Merge key logic (unit `None` vs `""`), quantity defaulting, import consolidation math (Decimals), update collision → merge.
- **API:** `APIClient` tests for CRUD, import happy path, import with pre-existing lines, non-member **404**, invalid range, bad quantity.
- **Factories:** `ShoppingListFactory`, `ShoppingListItemFactory`; compose with `HouseholdFactory` and schedule factories from Phase 4.

---

## 7. Suggested implementation order

| Step | Work |
| --- | --- |
| 1 | ORM models + migrations + admin |
| 2 | Merge-key helper + domain tests (pure functions) |
| 3 | `ShoppingListRepositoryPort` + Django implementation |
| 4 | Use cases: create, add (merge), update (merge-on-collision), remove item, delete list |
| 5 | `ImportScheduledMealsToShoppingList` use case + integration tests (schedule + recipes) |
| 6 | DRF serializers/views/urls + permissions |
| 7 | Factories + API tests |
| 8 | `AGENTS.md`; `CHANGELOG.md` for doc edits |

---

## 8. Verification checklist

- [ ] Migrations apply on Postgres; cascade delete list → items.
- [ ] Manual add: omitted quantity → **1**; merge same name+unit adds quantities.
- [ ] Import: inclusive range; each scheduled **occurrence** expands recipe lines; missing recipe quantity → **1**; missing unit → unset; consolidation across batch **and** existing lines.
- [ ] Post-import schedule edits do not change list rows.
- [ ] `UpdateShoppingListItem` duplicate-key policy implemented and tested.
- [ ] Non-member → **404** on household shopping routes.
- [ ] `pytest` green; ruff clean.
- [ ] `AGENTS.md` lists new endpoints.

---

## 9. Handoff to Phase 7

**Phase 7 (Frontend product slices):** Build shopping list **editor** with merge feedback, **import from date range** action, and list create/delete — consuming this API. Phase 7 also adds **`drf-spectacular`** and **OpenAPI codegen** for the SPA (see [`documentation/implementation-plan/phase-7/phase-7.md`](../phase-7/phase-7.md)); shopping list endpoints should be **accurately reflected** in the exported schema (`@extend_schema` where defaults are unclear).

---

## References

- Parent sequence: [`documentation/implementation-plan.md`](../../implementation-plan.md) (Phase 6 table).
- Prerequisites: [`documentation/implementation-plan/phase-4/phase-4.md`](../phase-4/phase-4.md) (schedule read patterns, `ScheduleRepositoryPort`), [`documentation/implementation-plan/phase-3/phase-3.md`](../phase-3/phase-3.md) (recipes / `RecipeItem` / `Ingredient`), [`documentation/implementation-plan/phase-5.md`](../phase-5.md) (handoff note — menus not required for import).
- Product: [`documentation/domain-definition.md`](../../domain-definition.md), [`documentation/commands.md`](../../commands.md), [`documentation/workflows.md`](../../workflows.md).
- Aggregates: [`documentation/aggregate-boundaries.md`](../../aggregate-boundaries.md) §6.
- Schedule port: [`schedule_repository.py`](../../../backend/meal_planning/application/ports/schedule_repository.py).
- Schedule DTOs: [`schedule.py`](../../../backend/meal_planning/application/dto/schedule.py).
- Charter: [`contributing/django-coding-charter.md`](../../../contributing/django-coding-charter.md).
- Runbook: [`AGENTS.md`](../../../AGENTS.md).
