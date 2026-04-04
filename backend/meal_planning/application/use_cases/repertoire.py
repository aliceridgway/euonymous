"""Repertoire use cases (dishes, recipes, recipe lines)."""

from decimal import Decimal
from uuid import UUID

from meal_planning.application.dto.repertoire import DishDetailDTO, DishSummaryDTO
from meal_planning.application.ports.dish_references import (
    MenuDishReferencesPort,
    ScheduleDishReferencesPort,
)
from meal_planning.application.ports.repertoire_repository import (
    RepertoireRepositoryPort,
)
from meal_planning.domain.exceptions import RemoveDishReferencesRequireConfirmation


def create_dish(
    repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    name: str,
) -> UUID:
    return repo.create_dish(household_id=household_id, name=name)


def update_dish_name(
    repo: RepertoireRepositoryPort, *, household_id: UUID, dish_id: UUID, name: str
) -> None:
    repo.update_dish_name(household_id=household_id, dish_id=dish_id, name=name)


def list_dishes(
    repo: RepertoireRepositoryPort, *, household_id: UUID
) -> list[DishSummaryDTO]:
    return repo.list_dishes(household_id=household_id)


def get_dish_detail(
    repo: RepertoireRepositoryPort, *, household_id: UUID, dish_id: UUID
) -> DishDetailDTO | None:
    return repo.get_dish_detail(household_id=household_id, dish_id=dish_id)


def add_recipe_item(
    repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    dish_id: UUID,
    ingredient_name: str,
    quantity: Decimal | None,
    unit: str | None,
) -> UUID:
    return repo.add_recipe_item(
        household_id=household_id,
        dish_id=dish_id,
        ingredient_name=ingredient_name,
        quantity=quantity,
        unit=unit,
    )


def update_recipe_item(
    repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    recipe_item_id: UUID,
    ingredient_name: str | None = None,
    set_ingredient_name: bool = False,
    quantity: Decimal | None = None,
    set_quantity: bool = False,
    unit: str | None = None,
    set_unit: bool = False,
) -> None:
    repo.update_recipe_item(
        household_id=household_id,
        recipe_item_id=recipe_item_id,
        ingredient_name=ingredient_name,
        set_ingredient_name=set_ingredient_name,
        quantity=quantity,
        set_quantity=set_quantity,
        unit=unit,
        set_unit=set_unit,
    )


def remove_recipe_item(
    repo: RepertoireRepositoryPort, *, household_id: UUID, recipe_item_id: UUID
) -> None:
    repo.remove_recipe_item(household_id=household_id, recipe_item_id=recipe_item_id)


def set_recipe_method(
    repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    dish_id: UUID,
    method: str | None,
) -> None:
    repo.set_recipe_method(household_id=household_id, dish_id=dish_id, method=method)


def set_recipe_url(
    repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    dish_id: UUID,
    url: str | None,
) -> None:
    repo.set_recipe_url(household_id=household_id, dish_id=dish_id, url=url)


def remove_dish(
    repo: RepertoireRepositoryPort,
    schedule_port: ScheduleDishReferencesPort,
    menu_port: MenuDishReferencesPort,
    *,
    household_id: UUID,
    dish_id: UUID,
    confirm_strip_menu_and_schedule: bool,
) -> None:
    on_schedule = schedule_port.has_references(
        household_id=household_id,
        dish_id=dish_id,
    )
    on_menu = menu_port.has_references(household_id=household_id, dish_id=dish_id)
    if (on_schedule or on_menu) and not confirm_strip_menu_and_schedule:
        raise RemoveDishReferencesRequireConfirmation(
            "This dish appears on your schedule or menus. "
            "Confirm to remove it from those and delete the dish.",
        )
    if on_schedule:
        schedule_port.strip_references(household_id=household_id, dish_id=dish_id)
    if on_menu:
        menu_port.strip_references(household_id=household_id, dish_id=dish_id)
    repo.soft_delete_dish(household_id=household_id, dish_id=dish_id)
