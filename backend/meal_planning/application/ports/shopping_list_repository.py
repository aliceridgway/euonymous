"""Persistence port for household shopping lists."""

from decimal import Decimal
from typing import Protocol
from uuid import UUID

from meal_planning.application.dto.shopping_list import (
    ShoppingListDetailDTO,
    ShoppingListSummaryDTO,
)


class ShoppingListRepositoryPort(Protocol):
    def create_list(self, *, household_id: UUID, name: str) -> UUID: ...

    def list_exists_for_household(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
    ) -> bool: ...

    def list_summaries(self, *, household_id: UUID) -> list[ShoppingListSummaryDTO]: ...

    def get_detail(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
    ) -> ShoppingListDetailDTO | None: ...

    def update_list_name(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
        name: str,
    ) -> None: ...

    def delete_list(self, *, household_id: UUID, list_id: UUID) -> None: ...

    def add_or_merge_item(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
        name: str,
        quantity: Decimal,
        unit: str | None,
    ) -> None: ...

    def update_item(
        self,
        *,
        household_id: UUID,
        item_id: UUID,
        name: str | None,
        name_set: bool,
        quantity: Decimal | None,
        quantity_set: bool,
        unit: str | None,
        unit_set: bool,
    ) -> None: ...

    def delete_item(self, *, household_id: UUID, item_id: UUID) -> None: ...
