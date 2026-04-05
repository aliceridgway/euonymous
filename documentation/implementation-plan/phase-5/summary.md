# Phase 5 implementation summary

This note records what was **implemented** against [`documentation/implementation-plan/phase-5.md`](../phase-5.md). For goals, exit criteria, and sequence, use that plan.

## Scope

Phase 5 adds household **menus**: named blueprints with **N** ordered **menu days** (sequence positions, not calendar dates), each day holding **meals** that mirror the schedule shape (**mealtime** + **dish** references by **`dish_id`**, stable ordering, no duplicate dish per meal). **`CreateMenu`** / **`UpdateMenu`** persist structure; **`ApplyMenuToSchedule`** copies the blueprint onto **`start_date` .. `start_date + N - 1`** with **`overwrite_existing`** (clear range then copy by id, no name-based dish creation). **`MenuDishReferencesPort`** is implemented so **`RemoveDish`** detects menu usage, requires confirmation when needed, and **strips** menu links (cascade empty meals/days; **delete menu** when no days remain) in the same transaction as soft-delete.

## Backend (`backend/`)

### ORM models and admin

- **`Menu`** (`household`, **`name`**), **`MenuDay`** (`menu`, **`position`**), **`MenuMeal`** (`menu_day`, **`mealtime`**), **`MenuMealDish`** (`meal`, **`dish`**, **`position`**) in [`meal_planning/infrastructure/orm/models.py`](../../../backend/meal_planning/infrastructure/orm/models.py).
- **Uniqueness**: **`(menu, position)`** per menu day; **`(Lower(mealtime), menu_day)`** per meal; **`(meal, dish)`** on links. Indexes on **`(household, name)`** for **`Menu`** and **`(menu, position)`** for **`MenuDay`**.
- **Migration** [`0005_menu.py`](../../../backend/meal_planning/infrastructure/orm/migrations/0005_menu.py).
- **Admin** [`admin.py`](../../../backend/meal_planning/infrastructure/orm/admin.py): **`MenuAdmin`**, **`MenuDayAdmin`**, **`MenuMealAdmin`**, **`MenuMealDishAdmin`**.

### Domain and application layers

- **Domain errors** [`meal_planning/domain/exceptions.py`](../../../backend/meal_planning/domain/exceptions.py): **`ApplyMenuRangeNotEmpty`** (`apply_menu_range_not_empty`) when applying without overwrite into a range that already has scheduled meals. Mapped in [`interfaces/api/domain_errors.py`](../../../backend/meal_planning/interfaces/api/domain_errors.py).
- **Repertoire port** [`application/ports/repertoire_repository.py`](../../../backend/meal_planning/application/ports/repertoire_repository.py): **`assert_active_dishes_in_household`**; implementation in [`django_repertoire_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_repertoire_repository.py) for menu create/update/apply validation.
- **Schedule port** [`application/ports/schedule_repository.py`](../../../backend/meal_planning/application/ports/schedule_repository.py): **`scheduled_meals_exist_in_range`**, **`clear_schedule_in_range`**; implementation in [`django_schedule_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_schedule_repository.py).
- **Menu DTOs** [`application/dto/menu.py`](../../../backend/meal_planning/application/dto/menu.py); **repository port** [`application/ports/menu_repository.py`](../../../backend/meal_planning/application/ports/menu_repository.py).
- **Use cases** [`application/use_cases/menu.py`](../../../backend/meal_planning/application/use_cases/menu.py): **`list_menus`**, **`get_menu_detail`**, **`create_menu`**, **`update_menu`**, **`apply_menu_to_schedule`** (structure validation, stale/deleted dish checks, conflict vs clear+apply). Writes wrapped in **`transaction.atomic()`** in views.
- **Menu repository** [`infrastructure/repositories/django_menu_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_menu_repository.py): summaries, detail read (mealtime order aligned with schedule), create, update (replace **`days`** graph when provided), **`menu_references_deleted_dish`**, **`strip_dish_from_menus`**.
- **Menu reference port** [`infrastructure/repositories/django_menu_dish_references_port.py`](../../../backend/meal_planning/infrastructure/repositories/django_menu_dish_references_port.py): **`has_references`** / **`strip_references`** via ORM + repository strip.
- **`dish_views.py`** wires **`DjangoMenuDishReferencesPort`** (replacing the Phase 3 **no-op** stub on the hot path). **`stub_dish_reference_ports.NoOpMenuDishReferencesPort`** may remain for tests that inject fakes.

### API (`meal_planning/interfaces/api/`)

- **Serializers** [`serializers.py`](../../../backend/meal_planning/interfaces/api/serializers.py): nested **`CreateMenuSerializer`**, **`UpdateMenuSerializer`** (at least one of **`name`** / **`days`**; non-empty **`days`** when supplied), **`ApplyMenuSerializer`** (`start_date`, `overwrite_existing`).
- **`menu_views.py`**: **`GET/POST .../menus/`**, **`GET/PATCH .../menus/<menu_id>/`**, **`POST .../menus/<menu_id>/apply/`** → **204** on apply success; membership **404** for non-members. Routes in [`urls.py`](../../../backend/meal_planning/interfaces/api/urls.py): **`.../apply/`** registered **before** **`.../menus/<id>/`** to avoid path capture issues.
- See **[`AGENTS.md`](../../../AGENTS.md)** for payload shapes, **PATCH** semantics (full **`days`** replace when `days` is sent; reorder by list order), and error codes.

### Testing and tooling

- **Factories** [`tests/factories/menu.py`](../../../backend/tests/factories/menu.py): **`MenuFactory`**, **`MenuDayFactory`**, **`MenuMealFactory`**, **`MenuMealDishFactory`**.
- **Tests** [`tests/test_menu_api.py`](../../../backend/tests/test_menu_api.py): create (happy path, foreign dish, duplicate mealtime, duplicate dish on meal), list/detail/patch rename, apply (empty range, conflict **409**, overwrite), non-member **404**, **`RemoveDish`** with menu references (confirm required + strip deletes menu when last content removed).

## Frontend (`frontend/`)

**Not in scope** for Phase 5 (menu builder / apply UX is Phase 7). The API is ready for a later SPA slice.

## Documentation and configuration

- **[`AGENTS.md`](../../../AGENTS.md)**: Phase 5 menu endpoints and apply semantics; Phase 3 **`RemoveDish`** bullet updated (real **menu** references).
- **[`documentation/CHANGELOG.md`](../../CHANGELOG.md)**: entries for Phase 5 **AGENTS** (and this summary when added).
- **No new env vars** for Phase 5.

## Operational notes

- Run **`uv run python manage.py migrate`** after pulling (migration **`0005_menu`**). **`pytest`** uses SQLite in memory; production uses Postgres with the same migration.

## Plan checklist vs this work

Phase 5 plan items (menu persistence + invariants, create/update/apply, **`MenuDishReferencesPort`**, schedule range helpers, API, factories + tests, **`AGENTS.md`**) are **implemented**.

**Explicitly still out of scope** (per plan): shopping lists (Phase 6), full menu UI (Phase 7), OpenAPI.

## References

- Plan: [`documentation/implementation-plan/phase-5.md`](../phase-5.md)
- Phase 4 summary: [`documentation/implementation-plan/phase-4/summary.md`](../phase-4/summary.md)
- Agent runbook: [`AGENTS.md`](../../../AGENTS.md)
