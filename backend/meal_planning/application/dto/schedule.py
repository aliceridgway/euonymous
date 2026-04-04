"""Read models for household schedule API."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ScheduledDishLineDTO:
    id: UUID
    name: str


@dataclass(frozen=True, slots=True)
class ScheduleMealReadDTO:
    id: UUID
    mealtime: str
    dishes: tuple[ScheduledDishLineDTO, ...]


@dataclass(frozen=True, slots=True)
class ScheduleDayReadDTO:
    date: date
    meals: tuple[ScheduleMealReadDTO, ...]
