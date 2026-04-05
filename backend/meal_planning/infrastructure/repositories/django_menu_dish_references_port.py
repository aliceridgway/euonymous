"""Real MenuDishReferencesPort backed by menu ORM."""

from uuid import UUID

from meal_planning.application.ports.dish_references import MenuDishReferencesPort
from meal_planning.infrastructure.orm.models import MenuMealDish
from meal_planning.infrastructure.repositories.django_menu_repository import (
    DjangoMenuRepository,
)


class DjangoMenuDishReferencesPort(MenuDishReferencesPort):
    def __init__(self, menu_repo: DjangoMenuRepository | None = None) -> None:
        self._menu = menu_repo or DjangoMenuRepository()

    def has_references(self, *, household_id: UUID, dish_id: UUID) -> bool:
        return MenuMealDish.objects.filter(
            dish_id=dish_id,
            meal__menu_day__menu__household_id=household_id,
        ).exists()

    def strip_references(self, *, household_id: UUID, dish_id: UUID) -> None:
        self._menu.strip_dish_from_menus(
            household_id=household_id,
            dish_id=dish_id,
        )
