"""Real ScheduleDishReferencesPort backed by schedule ORM."""

from uuid import UUID

from meal_planning.application.ports.dish_references import ScheduleDishReferencesPort
from meal_planning.infrastructure.repositories.django_schedule_repository import (
    DjangoScheduleRepository,
)


class DjangoScheduleDishReferencesPort(ScheduleDishReferencesPort):
    def __init__(self, schedule_repo: DjangoScheduleRepository | None = None) -> None:
        self._schedule = schedule_repo or DjangoScheduleRepository()

    def has_references(self, *, household_id: UUID, dish_id: UUID) -> bool:
        return self._schedule.dish_referenced_on_schedule(
            household_id=household_id,
            dish_id=dish_id,
        )

    def strip_references(self, *, household_id: UUID, dish_id: UUID) -> None:
        self._schedule.strip_dish_from_schedule(
            household_id=household_id,
            dish_id=dish_id,
        )
