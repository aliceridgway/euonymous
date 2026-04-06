"""Persistence port for household schedule (days, meals, dish links)."""

from datetime import date
from typing import Protocol
from uuid import UUID

from meal_planning.application.dto.schedule import ScheduleDayReadDTO


class ScheduleRepositoryPort(Protocol):
    def list_days_in_range(
        self,
        *,
        household_id: UUID,
        start_date: date,
        end_date: date,
    ) -> list[ScheduleDayReadDTO]: ...

    def attach_dish_to_day_meal(
        self,
        *,
        household_id: UUID,
        day_date: date,
        mealtime: str,
        dish_id: UUID,
        leftovers: bool = False,
    ) -> None: ...

    def update_scheduled_meal_dish_leftovers(
        self,
        *,
        household_id: UUID,
        scheduled_meal_dish_id: UUID,
        leftovers: bool,
    ) -> None: ...

    def remove_dish_from_scheduled_meal(
        self,
        *,
        household_id: UUID,
        meal_id: UUID,
        dish_id: UUID,
    ) -> None: ...

    def strip_dish_from_schedule(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> None: ...

    def dish_referenced_on_schedule(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> bool: ...

    def scheduled_meals_exist_in_range(
        self,
        *,
        household_id: UUID,
        start_date: date,
        end_date: date,
    ) -> bool: ...

    def clear_schedule_in_range(
        self,
        *,
        household_id: UUID,
        start_date: date,
        end_date: date,
    ) -> None: ...
