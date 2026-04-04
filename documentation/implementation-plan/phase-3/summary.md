# Phase 3 implementation summary

This note records what was **implemented** against [`documentation/implementation-plan/phase-3/phase-3.md`](./phase-3.md). For goals, exit criteria, and sequence, use that plan.

## Scope

Phase 3 adds the household **repertoire**: **ingredients** (name unique per household), **dishes** with **soft delete** (active name unique per household), each dish’s **recipe** (optional **method** and **URL**, zero or more **recipe lines** with ingredient resolution by name, optional **quantity** / **unit**, **positive quantity** when present). **CRUD** is exposed under `/api/v1/` for household **members** only (non-members get **404** on dish routes). **`RemoveDish`** uses **schedule** and **menu** **ports** with Phase 4–5 **stub** adapters until real persistence exists; **pytest** includes use-case tests with **fake** ports to prove confirmation and strip behaviour.

## Backend (`backend/`)

### ORM models and admin

- **`Ingredient`**, **`Dish`** (`deleted_at` soft delete; default **`Dish.objects`** excludes deleted; **`Dish.all_objects`** for unfiltered access), **`Recipe`** (`OneToOneField` to **`Dish`**), **`RecipeItem`** (`position` for line order) in [`meal_planning/infrastructure/orm/models.py`](../../../backend/meal_planning/infrastructure/orm/models.py).
- **Uniqueness**: partial unique on **`(Lower(name), household)`** for active dishes; full unique on **`(Lower(name), household)`** for ingredients (PostgreSQL / SQLite compatible).
- **Migration** [`0003_repertoire.py`](../../../backend/meal_planning/infrastructure/orm/migrations/0003_repertoire.py).
- **Admin** [`admin.py`](../../../backend/meal_planning/infrastructure/orm/admin.py): `IngredientAdmin`, `DishAdmin` (queryset uses **`all_objects`**), `RecipeAdmin`, `RecipeItemAdmin`.

### Domain and application layers

- **Quantity** [`meal_planning/domain/quantity.py`](../../../backend/meal_planning/domain/quantity.py): **`validate_optional_positive_quantity`**.
- **Domain errors** [`meal_planning/domain/exceptions.py`](../../../backend/meal_planning/domain/exceptions.py): **`InvalidQuantity`**, **`DuplicateDishName`**, **`RemoveDishReferencesRequireConfirmation`** (with stable **`code`** values), mapped in [`interfaces/api/domain_errors.py`](../../../backend/meal_planning/interfaces/api/domain_errors.py).
- **DTOs** [`application/dto/repertoire.py`](../../../backend/meal_planning/application/dto/repertoire.py); **repository port** [`application/ports/repertoire_repository.py`](../../../backend/meal_planning/application/ports/repertoire_repository.py); **reference ports** [`application/ports/dish_references.py`](../../../backend/meal_planning/application/ports/dish_references.py).
- **Use cases** [`application/use_cases/repertoire.py`](../../../backend/meal_planning/application/use_cases/repertoire.py): create/rename/list/detail dish, recipe line add/update/remove, set method/URL, **`remove_dish`** (checks ports, optional confirm, strip, soft-delete). **`remove_dish`** transactional boundary: **`transaction.atomic()`** in **`DishRemoveView`**.
- **Repository** [`infrastructure/repositories/django_repertoire_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_repertoire_repository.py): ingredient **get-or-create** by **trimmed** name with **`name__iexact`** (aligns with DB case-insensitive uniqueness); **`IntegrityError`** → **`DuplicateDishName`** on dish create/rename.
- **Stubs** [`infrastructure/repositories/stub_dish_reference_ports.py`](../../../backend/meal_planning/infrastructure/repositories/stub_dish_reference_ports.py): **`NoOpScheduleDishReferencesPort`**, **`NoOpMenuDishReferencesPort`**.

### API (`meal_planning/interfaces/api/`)

- **Serializers** [`serializers.py`](../../../backend/meal_planning/interfaces/api/serializers.py): dish create/update, recipe patch (method + URL), add/update recipe item, **`RemoveDishSerializer`** (`confirm_strip_menu_and_schedule`).
- **`dish_views.py`**: list/create dishes; dish detail + rename; **`POST .../remove/`** for soft delete (not **DELETE** with body); **`PATCH .../recipe/`**; **`POST .../recipe-items/`**; **`PATCH` / `DELETE .../recipe-items/<id>/`** (household in path; line must belong to that household).
- **Routes** [`urls.py`](../../../backend/meal_planning/interfaces/api/urls.py): under **`households/<uuid>/dishes/`** and **`households/<uuid>/recipe-items/<uuid>/`** (see **[`AGENTS.md`](../../../AGENTS.md)** for the full list).

### Testing and tooling

- **Factories** [`tests/factories/repertoire.py`](../../../backend/tests/factories/repertoire.py): **`IngredientFactory`**, **`DishFactory`** (post-generation **recipe** shell), **`RecipeFactory`**, **`RecipeItemFactory`**.
- **Tests** [`tests/test_repertoire_api.py`](../../../backend/tests/test_repertoire_api.py): create/list/detail, duplicate dish name (case-insensitive **409**), non-member **404**, recipe patch/clear, recipe items create + ingredient reuse, update line (new ingredient name), invalid quantity **400**, remove line, remove dish without refs, soft-deleted excluded from list, wrong-household recipe item **404**, **`RemoveDish`** use-case tests with **observing** fake ports (confirmation required, strip calls on confirm, no strip when no refs).

## Frontend (`frontend/`)

**Not in scope** for Phase 3 (full repertoire UI is Phase 7). The API is ready for a later SPA slice.

## Documentation and configuration

- **[`AGENTS.md`](../../../AGENTS.md)**: Phase 3 repertoire endpoints and behaviour (including **`remove_dish`** confirmation contract and stubbed schedule/menu references).
- **No new env vars** for Phase 3.

## Operational notes

- Run **`uv run python manage.py migrate`** after pulling (migration **`0003_repertoire`**). **`pytest`** uses SQLite in memory; production uses Postgres with the same migration.

## Plan checklist vs this work

Phase 3 plan items (persistence, invariants, ingredient resolution on recipe lines, use cases aligned with **`commands.md`**, **`RemoveDish`** ports + stubs + fake-port tests, DRF API, factories, **`AGENTS.md`**) are **implemented**.

**Explicitly still out of scope** (per plan): schedule/menu **persistence** (stubs only), shopping list, full repertoire UI (Phase 7), OpenAPI.

## References

- Plan: [`documentation/implementation-plan/phase-3/phase-3.md`](./phase-3.md)
- Phase 2 summary: [`documentation/implementation-plan/phase-2/summary.md`](../phase-2/summary.md)
- Agent runbook: [`AGENTS.md`](../../../AGENTS.md)
