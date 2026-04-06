"""Menu blueprint use cases."""

from datetime import date, timedelta
from uuid import UUID

from meal_planning.application.dto.menu import MenuDayWriteDTO, MenuDetailDTO
from meal_planning.application.ports.menu_repository import MenuRepositoryPort
from meal_planning.application.ports.repertoire_repository import (
    RepertoireRepositoryPort,
)
from meal_planning.application.ports.schedule_repository import ScheduleRepositoryPort
from meal_planning.application.use_cases.schedule import (
    MAX_SCHEDULE_RANGE_DAYS,
    validate_inclusive_date_range,
)
from meal_planning.domain.exceptions import (
    ApplyMenuRangeNotEmpty,
    NotFoundError,
    ValidationError,
)


def _validate_menu_days(days: tuple[MenuDayWriteDTO, ...]) -> None:
    if len(days) < 1:
        raise ValidationError("Menu must have at least one day.")
    for day in days:
        if len(day.meals) < 1:
            raise ValidationError("Each menu day must have at least one meal.")
        seen_mt: set[str] = set()
        for meal in day.meals:
            if len(meal.dishes) < 1:
                raise ValidationError("Each meal must include at least one dish.")
            mt_key = meal.mealtime.strip().lower()
            if mt_key in seen_mt:
                raise ValidationError("Duplicate mealtime on the same menu day.")
            seen_mt.add(mt_key)
            dish_ids = [e.dish_id for e in meal.dishes]
            if len(set(dish_ids)) != len(dish_ids):
                raise ValidationError(
                    "The same dish cannot be added twice to one meal.",
                )


def _collect_dish_ids_from_write(
    days: tuple[MenuDayWriteDTO, ...],
) -> frozenset[UUID]:
    out: set[UUID] = set()
    for day in days:
        for meal in day.meals:
            for entry in meal.dishes:
                out.add(entry.dish_id)
    return frozenset(out)


def _collect_dish_ids_from_detail(detail: MenuDetailDTO) -> frozenset[UUID]:
    out: set[UUID] = set()
    for day in detail.days:
        for meal in day.meals:
            for d in meal.dishes:
                out.add(d.id)
    return frozenset(out)


def list_menus(
    menu_repo: MenuRepositoryPort,
    *,
    household_id: UUID,
):
    return menu_repo.list_summaries(household_id=household_id)


def get_menu_detail(
    menu_repo: MenuRepositoryPort,
    *,
    household_id: UUID,
    menu_id: UUID,
) -> MenuDetailDTO:
    detail = menu_repo.get_detail(household_id=household_id, menu_id=menu_id)
    if not detail:
        raise NotFoundError("Menu not found.")
    return detail


def create_menu(
    menu_repo: MenuRepositoryPort,
    repertoire_repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    name: str,
    days: tuple[MenuDayWriteDTO, ...],
) -> UUID:
    _validate_menu_days(days)
    dish_ids = _collect_dish_ids_from_write(days)
    repertoire_repo.assert_active_dishes_in_household(
        household_id=household_id,
        dish_ids=dish_ids,
    )
    return menu_repo.create_menu(
        household_id=household_id,
        name=name,
        days=days,
    )


def update_menu(
    menu_repo: MenuRepositoryPort,
    repertoire_repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    menu_id: UUID,
    name: str | None,
    days: tuple[MenuDayWriteDTO, ...] | None,
) -> None:
    if days is not None:
        _validate_menu_days(days)
        dish_ids = _collect_dish_ids_from_write(days)
        repertoire_repo.assert_active_dishes_in_household(
            household_id=household_id,
            dish_ids=dish_ids,
        )
    menu_repo.update_menu(
        household_id=household_id,
        menu_id=menu_id,
        name=name,
        days=days,
    )


def apply_menu_to_schedule(
    menu_repo: MenuRepositoryPort,
    schedule_repo: ScheduleRepositoryPort,
    repertoire_repo: RepertoireRepositoryPort,
    *,
    household_id: UUID,
    menu_id: UUID,
    start_date: date,
    overwrite_existing: bool,
) -> None:
    detail = menu_repo.get_detail(household_id=household_id, menu_id=menu_id)
    if not detail:
        raise NotFoundError("Menu not found.")
    n_days = len(detail.days)
    if n_days < 1:
        raise ValidationError("Menu must have at least one day.")
    if n_days > MAX_SCHEDULE_RANGE_DAYS:
        raise ValidationError(
            f"A menu may span at most {MAX_SCHEDULE_RANGE_DAYS} days.",
        )
    end_date = start_date + timedelta(days=n_days - 1)
    validate_inclusive_date_range(start_date, end_date)
    if menu_repo.menu_references_deleted_dish(
        household_id=household_id,
        menu_id=menu_id,
    ):
        raise ValidationError(
            "This menu references a removed dish. Update the menu before applying.",
        )
    dish_ids = _collect_dish_ids_from_detail(detail)
    repertoire_repo.assert_active_dishes_in_household(
        household_id=household_id,
        dish_ids=dish_ids,
    )
    if not overwrite_existing and schedule_repo.scheduled_meals_exist_in_range(
        household_id=household_id,
        start_date=start_date,
        end_date=end_date,
    ):
        raise ApplyMenuRangeNotEmpty(
            "There are already meals scheduled in this date range. "
            "Pass overwrite_existing=true to replace them.",
        )
    schedule_repo.clear_schedule_in_range(
        household_id=household_id,
        start_date=start_date,
        end_date=end_date,
    )
    for i, day in enumerate(detail.days):
        target_date = start_date + timedelta(days=i)
        for meal in day.meals:
            for dline in meal.dishes:
                schedule_repo.attach_dish_to_day_meal(
                    household_id=household_id,
                    day_date=target_date,
                    mealtime=meal.mealtime,
                    dish_id=dline.id,
                    leftovers=dline.leftovers,
                )
