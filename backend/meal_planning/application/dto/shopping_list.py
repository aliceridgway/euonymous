"""Read models for shopping list API."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ShoppingListItemReadDTO:
    id: UUID
    name: str
    quantity: Decimal
    unit: str | None


@dataclass(frozen=True, slots=True)
class ShoppingListSummaryDTO:
    id: UUID
    name: str
    item_count: int
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class ShoppingListDetailDTO:
    id: UUID
    name: str
    updated_at: datetime
    items: tuple[ShoppingListItemReadDTO, ...]
