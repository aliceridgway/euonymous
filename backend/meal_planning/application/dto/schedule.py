"""Read models for household schedule API."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ScheduledDishLineDTO:
    """`id` is the dish; `scheduled_meal_dish_id` is the meal–dish link (for PATCH)."""

    scheduled_meal_dish_id: UUID
    id: UUID
    name: str
    leftovers: bool


@dataclass(frozen=True, slots=True)
class ScheduleMealReadDTO:
    id: UUID
    mealtime: str
    dishes: tuple[ScheduledDishLineDTO, ...]


@dataclass(frozen=True, slots=True)
class ScheduleDayReadDTO:
    date: date
    meals: tuple[ScheduleMealReadDTO, ...]
