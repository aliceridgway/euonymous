"""Persistence port for household repertoire (dishes, recipes, ingredients)."""

from decimal import Decimal
from typing import Protocol
from uuid import UUID

from meal_planning.application.dto.repertoire import (
    DishDetailDTO,
    DishSummaryDTO,
    RecipeLineDTO,
)


class RepertoireRepositoryPort(Protocol):
    def create_dish(self, *, household_id: UUID, name: str) -> UUID: ...

    def get_or_create_active_dish_by_name(
        self,
        *,
        household_id: UUID,
        name: str,
    ) -> UUID:
        """Resolve active dish by trimmed name (case-insensitive).

        Creates dish with empty recipe when none matches.
        """
        ...

    def update_dish_name(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
        name: str,
    ) -> None: ...

    def list_dishes(self, *, household_id: UUID) -> list[DishSummaryDTO]: ...

    def get_dish_detail(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> DishDetailDTO | None: ...

    def recipe_lines_by_dish_id(
        self,
        *,
        household_id: UUID,
        dish_ids: frozenset[UUID],
    ) -> dict[UUID, tuple[RecipeLineDTO, ...]]:
        """Active dishes only; ordered recipe lines per dish (position, id)."""

    def add_recipe_item(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
        ingredient_name: str,
        quantity: Decimal | None,
        unit: str | None,
    ) -> UUID: ...

    def update_recipe_item(
        self,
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
        """set_* True applies that field; None clears quantity or unit."""

    def remove_recipe_item(
        self,
        *,
        household_id: UUID,
        recipe_item_id: UUID,
    ) -> None: ...

    def set_recipe_method(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
        method: str | None,
    ) -> None: ...

    def set_recipe_url(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
        url: str | None,
    ) -> None: ...

    def assert_active_dishes_in_household(
        self,
        *,
        household_id: UUID,
        dish_ids: frozenset[UUID],
    ) -> None:
        """Raises ValidationError if any id is missing, inactive, or wrong household."""

    def soft_delete_dish(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> None: ...
