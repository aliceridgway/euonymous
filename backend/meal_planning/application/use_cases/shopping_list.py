"""Shopping list use cases (manual lines and schedule import)."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from meal_planning.application.dto.shopping_list import (
    ShoppingListDetailDTO,
    ShoppingListSummaryDTO,
)
from meal_planning.application.ports.repertoire_repository import (
    RepertoireRepositoryPort,
)
from meal_planning.application.ports.schedule_repository import ScheduleRepositoryPort
from meal_planning.application.ports.shopping_list_repository import (
    ShoppingListRepositoryPort,
)
from meal_planning.application.use_cases.schedule import validate_inclusive_date_range
from meal_planning.domain.exceptions import InvalidQuantity, NotFoundError
from meal_planning.domain.shopping_list_normalization import (
    normalize_shopping_line_name,
    normalize_unit_bucket,
    require_positive_quantity,
)


def create_shopping_list(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    name: str,
) -> UUID:
    cleaned = (name or "").strip()
    return repo.create_list(household_id=household_id, name=cleaned)


def list_shopping_lists(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
) -> list[ShoppingListSummaryDTO]:
    return repo.list_summaries(household_id=household_id)


def get_shopping_list(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    list_id: UUID,
) -> ShoppingListDetailDTO | None:
    return repo.get_detail(household_id=household_id, list_id=list_id)


def patch_shopping_list(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    list_id: UUID,
    name: str,
) -> None:
    cleaned = (name or "").strip()
    repo.update_list_name(
        household_id=household_id,
        list_id=list_id,
        name=cleaned,
    )


def delete_shopping_list(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    list_id: UUID,
) -> None:
    repo.delete_list(household_id=household_id, list_id=list_id)


def add_shopping_list_item(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    list_id: UUID,
    name: str,
    quantity: Decimal | None,
    unit: str | None,
) -> None:
    q = Decimal("1") if quantity is None else quantity
    require_positive_quantity(q)
    repo.add_or_merge_item(
        household_id=household_id,
        list_id=list_id,
        name=name,
        quantity=q,
        unit=unit,
    )


def update_shopping_list_item(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    item_id: UUID,
    name_set: bool,
    name: str | None,
    quantity_set: bool,
    quantity: Decimal | None,
    unit_set: bool,
    unit: str | None,
) -> None:
    repo.update_item(
        household_id=household_id,
        item_id=item_id,
        name=name,
        name_set=name_set,
        quantity=quantity,
        quantity_set=quantity_set,
        unit=unit,
        unit_set=unit_set,
    )


def remove_shopping_list_item(
    repo: ShoppingListRepositoryPort,
    *,
    household_id: UUID,
    item_id: UUID,
) -> None:
    repo.delete_item(household_id=household_id, item_id=item_id)


def import_scheduled_meals_to_shopping_list(
    shopping_repo: ShoppingListRepositoryPort,
    schedule_repo: ScheduleRepositoryPort,
    repertoire_repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    list_id: UUID,
    start_date: date,
    end_date: date,
) -> None:
    validate_inclusive_date_range(start_date, end_date)
    if not shopping_repo.list_exists_for_household(
        household_id=household_id,
        list_id=list_id,
    ):
        raise NotFoundError("Shopping list not found.")
    days = schedule_repo.list_days_in_range(
        household_id=household_id,
        start_date=start_date,
        end_date=end_date,
    )
    ordered_occurrences: list[tuple[UUID, bool]] = []
    for day in days:
        for meal in day.meals:
            for dish in meal.dishes:
                ordered_occurrences.append((dish.id, dish.leftovers))
    if not ordered_occurrences:
        return
    dish_ids_for_lines = frozenset(
        did for did, is_leftovers in ordered_occurrences if not is_leftovers
    )
    lines_by_dish = repertoire_repo.recipe_lines_by_dish_id(
        household_id=household_id,
        dish_ids=dish_ids_for_lines,
    )
    for dish_id, is_leftovers in ordered_occurrences:
        if is_leftovers:
            continue
        for line in lines_by_dish.get(dish_id, ()):
            qty = line.quantity if line.quantity is not None else Decimal("1")
            if qty <= 0:
                raise InvalidQuantity("Imported quantity must be positive.")
            ing_name = normalize_shopping_line_name(line.ingredient_name)
            unit = normalize_unit_bucket(line.unit)
            shopping_repo.add_or_merge_item(
                household_id=household_id,
                list_id=list_id,
                name=ing_name,
                quantity=qty,
                unit=unit,
            )
