"""Django ORM implementation of schedule persistence."""

from datetime import date
from uuid import UUID

from django.db.models import Max, Prefetch
from django.db.models.functions import Lower

from meal_planning.application.dto.schedule import (
    ScheduleDayReadDTO,
    ScheduledDishLineDTO,
    ScheduleMealReadDTO,
)
from meal_planning.application.ports.schedule_repository import ScheduleRepositoryPort
from meal_planning.domain.exceptions import (
    DuplicateDishOnMeal,
    NotFoundError,
    ValidationError,
)
from meal_planning.infrastructure.orm.models import (
    Dish,
    ScheduledDay,
    ScheduledMeal,
    ScheduledMealDish,
)


def _normalize_mealtime(raw: str) -> str:
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValidationError("Mealtime is required.")
    return cleaned


class DjangoScheduleRepository(ScheduleRepositoryPort):
    def list_days_in_range(
        self,
        *,
        household_id: UUID,
        start_date: date,
        end_date: date,
    ) -> list[ScheduleDayReadDTO]:
        meal_qs = (
            ScheduledMeal.objects.annotate(_mt_ord=Lower("mealtime"))
            .order_by("_mt_ord", "mealtime", "id")
            .prefetch_related(
                Prefetch(
                    "meal_dishes",
                    queryset=(
                        ScheduledMealDish.objects.filter(
                            dish__deleted_at__isnull=True,
                        )
                        .select_related("dish")
                        .order_by("position", "id")
                    ),
                ),
            )
        )
        days = (
            ScheduledDay.objects.filter(
                household_id=household_id,
                date__gte=start_date,
                date__lte=end_date,
            )
            .prefetch_related(Prefetch("meals", queryset=meal_qs))
            .order_by("date")
        )
        out: list[ScheduleDayReadDTO] = []
        for day in days:
            meals_out: list[ScheduleMealReadDTO] = []
            for meal in day.meals.all():
                dishes = tuple(
                    ScheduledDishLineDTO(
                        scheduled_meal_dish_id=md.id,
                        id=md.dish_id,
                        name=md.dish.name,
                        leftovers=md.leftovers,
                    )
                    for md in meal.meal_dishes.all()
                )
                meals_out.append(
                    ScheduleMealReadDTO(
                        id=meal.id,
                        mealtime=meal.mealtime,
                        dishes=dishes,
                    ),
                )
            out.append(ScheduleDayReadDTO(date=day.date, meals=tuple(meals_out)))
        return out

    def attach_dish_to_day_meal(
        self,
        *,
        household_id: UUID,
        day_date: date,
        mealtime: str,
        dish_id: UUID,
        leftovers: bool = False,
    ) -> None:
        dish = Dish.objects.filter(
            pk=dish_id,
            household_id=household_id,
            deleted_at__isnull=True,
        ).first()
        if not dish:
            raise NotFoundError("Dish not found.")
        cleaned_mt = _normalize_mealtime(mealtime)
        day, _ = ScheduledDay.objects.get_or_create(
            household_id=household_id,
            date=day_date,
        )
        meal = (
            ScheduledMeal.objects.filter(day=day)
            .filter(mealtime__iexact=cleaned_mt)
            .first()
        )
        if not meal:
            meal = ScheduledMeal.objects.create(day=day, mealtime=cleaned_mt)
        if ScheduledMealDish.objects.filter(meal=meal, dish_id=dish_id).exists():
            raise DuplicateDishOnMeal(f"'{dish.name}' has already been added")
        agg = ScheduledMealDish.objects.filter(meal=meal).aggregate(m=Max("position"))
        pos = agg["m"]
        next_pos = (pos or 0) + 1
        ScheduledMealDish.objects.create(
            meal=meal,
            dish_id=dish_id,
            position=next_pos,
            leftovers=leftovers,
        )

    def update_scheduled_meal_dish_leftovers(
        self,
        *,
        household_id: UUID,
        scheduled_meal_dish_id: UUID,
        leftovers: bool,
    ) -> None:
        link = (
            ScheduledMealDish.objects.filter(pk=scheduled_meal_dish_id)
            .select_related("meal__day")
            .first()
        )
        if not link or link.meal.day.household_id != household_id:
            raise NotFoundError("Scheduled meal dish not found.")
        link.leftovers = leftovers
        link.save(update_fields=["leftovers"])

    def remove_dish_from_scheduled_meal(
        self,
        *,
        household_id: UUID,
        meal_id: UUID,
        dish_id: UUID,
    ) -> None:
        meal = ScheduledMeal.objects.filter(pk=meal_id).select_related("day").first()
        if not meal or meal.day.household_id != household_id:
            raise NotFoundError("Scheduled meal not found.")
        if not Dish.all_objects.filter(pk=dish_id, household_id=household_id).exists():
            raise NotFoundError("Dish not found.")
        link = ScheduledMealDish.objects.filter(meal=meal, dish_id=dish_id).first()
        if not link:
            raise NotFoundError("Dish is not on this meal.")
        self._delete_meal_dish_link(link)

    def strip_dish_from_schedule(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> None:
        links = list(
            ScheduledMealDish.objects.filter(
                dish_id=dish_id,
                meal__day__household_id=household_id,
            ).select_related("meal", "meal__day"),
        )
        for link in links:
            self._delete_meal_dish_link(link)

    def dish_referenced_on_schedule(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> bool:
        return ScheduledMealDish.objects.filter(
            dish_id=dish_id,
            meal__day__household_id=household_id,
        ).exists()

    def scheduled_meals_exist_in_range(
        self,
        *,
        household_id: UUID,
        start_date: date,
        end_date: date,
    ) -> bool:
        return ScheduledMeal.objects.filter(
            day__household_id=household_id,
            day__date__gte=start_date,
            day__date__lte=end_date,
        ).exists()

    def clear_schedule_in_range(
        self,
        *,
        household_id: UUID,
        start_date: date,
        end_date: date,
    ) -> None:
        ScheduledDay.objects.filter(
            household_id=household_id,
            date__gte=start_date,
            date__lte=end_date,
        ).delete()

    def _delete_meal_dish_link(self, link: ScheduledMealDish) -> None:
        meal = link.meal
        day = meal.day
        link.delete()
        if not meal.meal_dishes.exists():
            meal.delete()
            if not day.meals.exists():
                day.delete()
