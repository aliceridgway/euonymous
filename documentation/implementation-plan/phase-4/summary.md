# Phase 4 implementation summary

This note records what was **implemented** against [`documentation/implementation-plan/phase-4/phase-4.md`](./phase-4.md). For goals, exit criteria, and sequence, use that plan.

## Scope

Phase 4 adds the household **schedule**: **calendar days** that exist only while they have at least one **meal**, each meal keyed by a **mealtime** label with **dish references** (repertoire dishes by id, stable **`position`** on links). **`ScheduleMeal`** resolves **`dish_name`** with the same **trim + case-insensitive** rules as Phase 3 repertoire and **creates** an active dish + empty recipe when needed (**`get_or_create_active_dish_by_name`** on the repertoire repository). **`RemoveDishFromScheduledMeal`** removes a link and **cascade-deletes** empty meals and empty days. **`ScheduleDishReferencesPort`** is implemented for real ORM data so **`RemoveDish`** can detect schedule usage, require confirmation, and **strip** schedule links in the same **`transaction.atomic()`** as soft-delete. **`MenuDishReferencesPort`** remains a **stub** (Phase 5).

## Backend (`backend/`)

### ORM models and admin

- **`ScheduledDay`** (`household`, **`date`**), **`ScheduledMeal`** (`day`, **`mealtime`**), **`ScheduledMealDish`** (`meal`, **`dish`**, **`position`**) in [`meal_planning/infrastructure/orm/models.py`](../../../backend/meal_planning/infrastructure/orm/models.py).
- **Uniqueness**: **`(household, date)`** per day; **`(Lower(mealtime), day)`** per meal (case-insensitive mealtime per day); **`(meal, dish)`** on links. Index **`(household_id, date)`** on **`ScheduledDay`** for range queries.
- **Migration** [`0004_schedule.py`](../../../backend/meal_planning/infrastructure/orm/migrations/0004_schedule.py).
- **Admin** [`admin.py`](../../../backend/meal_planning/infrastructure/orm/admin.py): **`ScheduledDayAdmin`**, **`ScheduledMealAdmin`**, **`ScheduledMealDishAdmin`**.

### Domain and application layers

- **Domain errors** [`meal_planning/domain/exceptions.py`](../../../backend/meal_planning/domain/exceptions.py): **`DuplicateDishOnMeal`** (`duplicate_dish_on_meal`) with message **`'{dish name}' has already been added`** (domain story); **`NotFoundError`** / **`ValidationError`** for meal scope, missing links, and invalid **date range** (e.g. **`end_date` before `start_date`**, span over **366** days). Mapped in [`interfaces/api/domain_errors.py`](../../../backend/meal_planning/interfaces/api/domain_errors.py).
- **Repertoire port** [`application/ports/repertoire_repository.py`](../../../backend/meal_planning/application/ports/repertoire_repository.py): **`get_or_create_active_dish_by_name`**; implementation in [`django_repertoire_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_repertoire_repository.py) (lookup **`name__iexact`**, then **`create_dish`**, retry after **`DuplicateDishName`** on races).
- **Schedule DTOs** [`application/dto/schedule.py`](../../../backend/meal_planning/application/dto/schedule.py); **repository port** [`application/ports/schedule_repository.py`](../../../backend/meal_planning/application/ports/schedule_repository.py).
- **Use cases** [`application/use_cases/schedule.py`](../../../backend/meal_planning/application/use_cases/schedule.py): **`list_schedule`**, **`schedule_meal`** (orchestrates repertoire + schedule repo), **`remove_dish_from_scheduled_meal`**. Write paths use **`transaction.atomic()`** in views.
- **Schedule repository** [`infrastructure/repositories/django_schedule_repository.py`](../../../backend/meal_planning/infrastructure/repositories/django_schedule_repository.py): range read with **`Prefetch`**; **`attach_dish_to_day_meal`** (active dish only); **`remove_dish_from_scheduled_meal`** and **`strip_dish_from_schedule`** share **`_delete_meal_dish_link`** cascade logic.
- **Schedule reference port** [`infrastructure/repositories/django_schedule_dish_references_port.py`](../../../backend/meal_planning/infrastructure/repositories/django_schedule_dish_references_port.py): delegates to **`DjangoScheduleRepository`** for **`has_references`** / **`strip_references`**.
- **Stub** [`infrastructure/repositories/stub_dish_reference_ports.py`](../../../backend/meal_planning/infrastructure/repositories/stub_dish_reference_ports.py): **`NoOpScheduleDishReferencesPort`** retained for tests that inject fakes; **`dish_views`** wires the **Django** schedule port (see below).

### API (`meal_planning/interfaces/api/`)

- **Serializers** [`serializers.py`](../../../backend/meal_planning/interfaces/api/serializers.py): **`ScheduleDateRangeQuerySerializer`** (`start_date`, `end_date`), **`ScheduleMealWriteSerializer`** (`date`, `mealtime`, `dish_name`).
- **`schedule_views.py`**: **`GET .../schedule/`** (query params); **`POST .../schedule/meals/`** → **204**; **`DELETE .../schedule/meals/<meal_id>/dishes/<dish_id>/`** → **204**; membership enforced like Phase 3 (**404** non-member).
- **`dish_views.py`**: **`RemoveDish`** uses **`django_schedule_dish_references_port`** (no schedule stub on the hot path).
- **Routes** [`urls.py`](../../../backend/meal_planning/interfaces/api/urls.py): schedule paths registered with the **meal-dish** **DELETE** route before **`.../schedule/meals/`** to avoid ambiguity. See **[`AGENTS.md`](../../../AGENTS.md)** for the full list and ordering notes (**mealtimes** by **`Lower(mealtime)`**, then **`mealtime`**, then **`id`**; **read** omits soft-deleted dishes via **`dish__deleted_at__isnull=True`** on links).

### Testing and tooling

- **Factories** [`tests/factories/schedule.py`](../../../backend/tests/factories/schedule.py): **`ScheduledDayFactory`**, **`ScheduledMealFactory`**, **`ScheduledMealDishFactory`** (composed with **`HouseholdFactory`** / **`DishFactory`**).
- **Tests** [`tests/test_schedule_api.py`](../../../backend/tests/test_schedule_api.py): schedule meal **creates** dish vs **reuses** case-insensitive name; duplicate on same meal **409** + message substring; remove one of two dishes leaves meal; remove last dish drops meal and day; **GET** range grouping and mealtime order; non-member **404**; **`RemoveDish`** confirmation when scheduled + confirm strips graph and soft-deletes; strip + soft-delete in one transaction (repository-level check).

## Frontend (`frontend/`)

**Not in scope** for Phase 4 (full schedule UI is Phase 7). The API is ready for a later SPA slice.

## Documentation and configuration

- **[`AGENTS.md`](../../../AGENTS.md)**: Phase 4 schedule endpoints, date-range and mealtime ordering, **`duplicate_dish_on_meal`**, cascade delete behaviour; Phase 3 **`RemoveDish`** bullet updated (real **schedule** references; **menu** still stub).
- **[`documentation/CHANGELOG.md`](../../CHANGELOG.md)**: entry for **AGENTS** Phase 4 documentation (and this summary when added).
- **No new env vars** for Phase 4.

## Operational notes

- Run **`uv run python manage.py migrate`** after pulling (migration **`0004_schedule`**). **`pytest`** uses SQLite in memory; production uses Postgres with the same migration.

## Plan checklist vs this work

Phase 4 plan items (persistence + constraints, **`ScheduleMeal`** + **`RemoveDishFromScheduledMeal`**, **`RemoveDish`** integration via **`ScheduleDishReferencesPort`**, range **GET**, write endpoints, factories + tests, **`AGENTS.md`**) are **implemented**.

**Explicitly still out of scope** (per plan): **menus** and **`MenuDishReferencesPort`** persistence, shopping lists, full schedule UI (Phase 7), OpenAPI.

## References

- Plan: [`documentation/implementation-plan/phase-4/phase-4.md`](./phase-4.md)
- Phase 3 summary: [`documentation/implementation-plan/phase-3/summary.md`](../phase-3/summary.md)
- Agent runbook: [`AGENTS.md`](../../../AGENTS.md)
