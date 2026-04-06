"""DTOs for household menus (blueprint read/write)."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class MenuDishLineDTO:
    id: UUID
    name: str
    leftovers: bool


@dataclass(frozen=True, slots=True)
class MenuMealReadDTO:
    id: UUID
    mealtime: str
    dishes: tuple[MenuDishLineDTO, ...]


@dataclass(frozen=True, slots=True)
class MenuDayReadDTO:
    id: UUID
    position: int
    meals: tuple[MenuMealReadDTO, ...]


@dataclass(frozen=True, slots=True)
class MenuDetailDTO:
    id: UUID
    name: str
    days: tuple[MenuDayReadDTO, ...]


@dataclass(frozen=True, slots=True)
class MenuSummaryDTO:
    id: UUID
    name: str
    day_count: int


@dataclass(frozen=True, slots=True)
class MenuDishWriteEntryDTO:
    dish_id: UUID
    leftovers: bool = False


@dataclass(frozen=True, slots=True)
class MenuMealWriteDTO:
    mealtime: str
    dishes: tuple[MenuDishWriteEntryDTO, ...]


@dataclass(frozen=True, slots=True)
class MenuDayWriteDTO:
    meals: tuple[MenuMealWriteDTO, ...]
