"""Read DTOs for repertoire (dishes and recipe lines)."""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class DishSummaryDTO:
    id: UUID
    name: str


@dataclass(frozen=True)
class RecipeLineDTO:
    id: UUID
    ingredient_id: UUID
    ingredient_name: str
    quantity: Decimal | None
    unit: str | None
    position: int


@dataclass(frozen=True)
class DishDetailDTO:
    id: UUID
    name: str
    method: str
    url: str
    items: tuple[RecipeLineDTO, ...]
