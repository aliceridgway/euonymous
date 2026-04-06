"""Schedule use cases (plan meals on calendar days)."""

from datetime import date
from uuid import UUID

from meal_planning.application.dto.schedule import ScheduleDayReadDTO
from meal_planning.application.ports.repertoire_repository import (
    RepertoireRepositoryPort,
)
from meal_planning.application.ports.schedule_repository import ScheduleRepositoryPort
from meal_planning.domain.exceptions import ValidationError

MAX_SCHEDULE_RANGE_DAYS = 366


def validate_inclusive_date_range(start_date: date, end_date: date) -> None:
    """Reject inverted or too-long inclusive ranges (schedule + shopping import)."""
    if end_date < start_date:
        raise ValidationError("end_date must be on or after start_date.")
    span = (end_date - start_date).days + 1
    if span > MAX_SCHEDULE_RANGE_DAYS:
        raise ValidationError(
            f"Date range must span at most {MAX_SCHEDULE_RANGE_DAYS} days.",
        )


def list_schedule(
    repo: ScheduleRepositoryPort,
    *,
    household_id: UUID,
    start_date: date,
    end_date: date,
) -> list[ScheduleDayReadDTO]:
    validate_inclusive_date_range(start_date, end_date)
    return repo.list_days_in_range(
        household_id=household_id,
        start_date=start_date,
        end_date=end_date,
    )


def schedule_meal(
    repertoire_repo: RepertoireRepositoryPort,
    schedule_repo: ScheduleRepositoryPort,
    *,
    household_id: UUID,
    day_date: date,
    mealtime: str,
    dish_name: str,
    leftovers: bool = False,
) -> None:
    dish_id = repertoire_repo.get_or_create_active_dish_by_name(
        household_id=household_id,
        name=dish_name,
    )
    schedule_repo.attach_dish_to_day_meal(
        household_id=household_id,
        day_date=day_date,
        mealtime=mealtime,
        dish_id=dish_id,
        leftovers=leftovers,
    )


def patch_scheduled_meal_dish_leftovers(
    schedule_repo: ScheduleRepositoryPort,
    *,
    household_id: UUID,
    scheduled_meal_dish_id: UUID,
    leftovers: bool,
) -> None:
    schedule_repo.update_scheduled_meal_dish_leftovers(
        household_id=household_id,
        scheduled_meal_dish_id=scheduled_meal_dish_id,
        leftovers=leftovers,
    )


def remove_dish_from_scheduled_meal(
    schedule_repo: ScheduleRepositoryPort,
    *,
    household_id: UUID,
    meal_id: UUID,
    dish_id: UUID,
) -> None:
    schedule_repo.remove_dish_from_scheduled_meal(
        household_id=household_id,
        meal_id=meal_id,
        dish_id=dish_id,
    )
