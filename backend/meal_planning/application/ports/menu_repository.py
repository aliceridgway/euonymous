"""Persistence port for household menus."""

from typing import Protocol
from uuid import UUID

from meal_planning.application.dto.menu import (
    MenuDayWriteDTO,
    MenuDetailDTO,
    MenuSummaryDTO,
)


class MenuRepositoryPort(Protocol):
    def list_summaries(self, *, household_id: UUID) -> list[MenuSummaryDTO]: ...

    def get_detail(
        self,
        *,
        household_id: UUID,
        menu_id: UUID,
    ) -> MenuDetailDTO | None: ...

    def create_menu(
        self,
        *,
        household_id: UUID,
        name: str,
        days: tuple[MenuDayWriteDTO, ...],
    ) -> UUID: ...

    def update_menu(
        self,
        *,
        household_id: UUID,
        menu_id: UUID,
        name: str | None,
        days: tuple[MenuDayWriteDTO, ...] | None,
    ) -> None: ...

    def menu_references_deleted_dish(
        self,
        *,
        household_id: UUID,
        menu_id: UUID,
    ) -> bool: ...

    def strip_dish_from_menus(self, *, household_id: UUID, dish_id: UUID) -> None: ...
