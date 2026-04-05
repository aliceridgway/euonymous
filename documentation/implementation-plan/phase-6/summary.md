# Phase 6 implementation summary

This note records what was **implemented** against [`documentation/implementation-plan/phase-6/phase-6.md`](./phase-6.md). For goals, exit criteria, and sequence, use that plan.

## Scope

Phase 6 adds household **shopping lists**: a **`ShoppingList`** root per household (optional display **`name`**) with **`ShoppingListItem`** lines (**`name`**, positive **`quantity`**, optional **`unit`**). **Merge key** is **trimmed `name`** (case-sensitive) plus a **unit bucket** where **`null` and empty string are equivalent** (“no unit”); same key → **one row** with **summed** quantities on manual add and on **schedule import**. Manual **`quantity`** defaults to **1** when omitted. **`ImportScheduledMealsToShoppingList`** walks the **schedule** in range (same ordering as schedule **GET**), expands **recipe lines per scheduled dish occurrence**, consolidates with **existing** list lines and within the batch, and leaves **no durable link** to the schedule afterward. **`PATCH`** on an item that would duplicate another line’s merge key **merges** into the updated row (quantities summed; **name** / **unit** reflect that row after the patch) and deletes the other row.

## Backend (`backend/`)

### ORM models and admin

- **`ShoppingList`** (`household`, **`name`** blank-OK, **`created_at`**, **`updated_at`**) and **`ShoppingListItem`** (`shopping_list` **`CASCADE`**, **`name`**, **`quantity`**, optional **`unit`**) in [`meal_planning/infrastructure/orm/models.py`](../../../backend/meal_planning/infrastructure/orm/models.py).
- **Indexes**: **`(household)`** on **`ShoppingList`**; **`(shopping_list)`** on **`ShoppingListItem`**. Items ordered in reads by **`id`** (creation order).
- **Migration** [`0006_shopping_lists.py`](../../../backend/meal_planning/infrastructure/orm/migrations/0006_shopping_lists.py).
- **Admin** [`admin.py`](../../../backend/meal_planning/infrastructure/orm/admin.py): **`ShoppingListAdmin`**, **`ShoppingListItemAdmin`**.

### Domain and application layers

- **Normalisation** [`meal_planning/domain/shopping_list_normalization.py`](../../../backend/meal_planning/domain/shopping_list_normalization.py): trimmed non-empty **`name`**, unit bucket, **`require_positive_quantity`** (uses **`InvalidQuantity`** / **`validation_error`** vs **`invalid_quantity`** in API).
- **DTOs** [`application/dto/shopping_list.py`](../../../backend/meal_planning/application/dto/shopping_list.py): summaries, detail, item read shapes.
- **Ports** [`application/ports/shopping_list_repository.py`](../../../backend/meal_planning/application/ports/shopping_list_repository.py): create/list/detail/rename/delete list, **`list_exists_for_household`**, add-or-merge line, patch item (with **`name_set` / `quantity_set` / `unit_set`** flags), delete item.
- **Shopping repository** [`infrastructure/repositories/django_shopping_list_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_shopping_list_repository.py): merge queries (including **`unit__isnull=True`** for the no-unit bucket), **`updated_at`** bumps on item mutations.
- **Use cases** [`application/use_cases/shopping_list.py`](../../../backend/meal_planning/application/use_cases/shopping_list.py): create, list, get, patch name, delete list, add item, update item, remove item, **`import_scheduled_meals_to_shopping_list`**.
- **Shared date-range validation** [`application/use_cases/schedule.py`](../../../backend/meal_planning/application/use_cases/schedule.py): **`validate_inclusive_date_range`** (inverted range and **366**-day cap) used by **`list_schedule`**, menu **`apply`**, and shopping import; **`menu.py`** imports this instead of a private helper.
- **Repertoire port** extension: **`recipe_lines_by_dish_id`** in [`application/ports/repertoire_repository.py`](../../../backend/meal_planning/application/ports/repertoire_repository.py); implementation in [`django_repertoire_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_repertoire_repository.py) for batched recipe lines on **active** dishes (import path).

### API (`meal_planning/interfaces/api/`)

- **Serializers** [`serializers.py`](../../../backend/meal_planning/interfaces/api/serializers.py): **`CreateShoppingListSerializer`**, **`PatchShoppingListSerializer`**, **`AddShoppingListItemSerializer`**, **`UpdateShoppingListItemSerializer`** (at least one of **`name`**, **`quantity`**, **`unit`**), **`ImportScheduleToShoppingListSerializer`** (`start_date`, `end_date`).
- **`shopping_views.py`**: **`GET/POST .../shopping-lists/`**, **`GET/PATCH/DELETE .../shopping-lists/<id>/`**, **`POST .../shopping-lists/<id>/items/`**, **`PATCH/DELETE .../shopping-list-items/<item_id>/`**, **`POST .../shopping-lists/<id>/import-schedule/`** → **204** where applicable; **201** + **`{ "id" }`** on create; membership **404** for non-members. Routes in [`urls.py`](../../../backend/meal_planning/interfaces/api/urls.py): **`import-schedule/`** and **`items/`** registered **before** the list detail path.
- See **[`AGENTS.md`](../../../AGENTS.md)** for payload shapes, merge/import semantics (**import is not idempotent**), and error codes.

### Testing and tooling

- **Factories** [`tests/factories/shopping_list.py`](../../../backend/tests/factories/shopping_list.py): **`ShoppingListFactory`**, **`ShoppingListItemFactory`**.
- **Tests** [`tests/test_shopping_list_normalization.py`](../../../backend/tests/test_shopping_list_normalization.py): merge-key helpers and positive quantity.
- **Tests** [`tests/test_shopping_list_api.py`](../../../backend/tests/test_shopping_list_api.py): create/list, merge on add, default quantity **1**, import consolidation (duplicate dish occurrences + pre-existing line), missing recipe quantity → **1**, update-merge collision, non-member **404**, invalid date range **400**, non-positive quantity **400**.

## Frontend (`frontend/`)

**Not in scope** for Phase 6 (shopping list editor / import UX is Phase 7). The API is ready for a later SPA slice.

## Documentation and configuration

- **[`AGENTS.md`](../../../AGENTS.md)**: Phase 6 shopping list endpoints and merge/import rules.
- **[`documentation/CHANGELOG.md`](../../CHANGELOG.md)**: entries for Phase 6 **AGENTS** and this summary.
- **No new env vars** for Phase 6.

## Operational notes

- Run **`uv run python manage.py migrate`** after pulling (migration **`0006_shopping_lists`**). **`pytest`** uses SQLite in memory; production uses Postgres with the same migration.

## Plan checklist vs this work

Phase 6 plan items (persistence + cascade, merge on add/update/import, schedule snapshot import via **`ScheduleRepositoryPort`** + recipe expansion, API, factories + tests, **`AGENTS.md`**) are **implemented**.

**Explicitly still out of scope** (per plan): rich shopping UI (Phase 7), import from menus directly, inventory/pricing, undo import. **drf-spectacular / OpenAPI codegen** is **Phase 7** (not Phase 6) — see [`phase-7/phase-7.md`](../phase-7/phase-7.md).

## References

- Plan: [`documentation/implementation-plan/phase-6/phase-6.md`](./phase-6.md)
- Phase 5 summary: [`documentation/implementation-plan/phase-5/summary.md`](../phase-5/summary.md)
- Agent runbook: [`AGENTS.md`](../../../AGENTS.md)
