"""Django ORM implementation of menu persistence."""

from uuid import UUID

from django.db.models import Count, Prefetch
from django.db.models.functions import Lower

from meal_planning.application.dto.menu import (
    MenuDayReadDTO,
    MenuDayWriteDTO,
    MenuDetailDTO,
    MenuDishLineDTO,
    MenuMealReadDTO,
    MenuSummaryDTO,
)
from meal_planning.application.ports.menu_repository import MenuRepositoryPort
from meal_planning.domain.exceptions import NotFoundError, ValidationError
from meal_planning.infrastructure.orm.models import (
    Menu,
    MenuDay,
    MenuMeal,
    MenuMealDish,
)


def _normalize_mealtime(raw: str) -> str:
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValidationError("Mealtime is required.")
    return cleaned


class DjangoMenuRepository(MenuRepositoryPort):
    def list_summaries(self, *, household_id: UUID) -> list[MenuSummaryDTO]:
        rows = (
            Menu.objects.filter(household_id=household_id)
            .annotate(day_count=Count("menu_days"))
            .order_by("name")
        )
        return [
            MenuSummaryDTO(id=m.id, name=m.name, day_count=m.day_count) for m in rows
        ]

    def get_detail(self, *, household_id: UUID, menu_id: UUID) -> MenuDetailDTO | None:
        menu = (
            Menu.objects.filter(pk=menu_id, household_id=household_id)
            .prefetch_related(
                Prefetch(
                    "menu_days",
                    queryset=(
                        MenuDay.objects.order_by("position").prefetch_related(
                            Prefetch(
                                "meals",
                                queryset=(
                                    MenuMeal.objects.annotate(
                                        _mt_ord=Lower("mealtime"),
                                    )
                                    .order_by("_mt_ord", "mealtime", "id")
                                    .prefetch_related(
                                        Prefetch(
                                            "meal_dishes",
                                            queryset=(
                                                MenuMealDish.objects.filter(
                                                    dish__deleted_at__isnull=True,
                                                )
                                                .select_related("dish")
                                                .order_by("position", "id")
                                            ),
                                        ),
                                    )
                                ),
                            ),
                        )
                    ),
                ),
            )
            .first()
        )
        if not menu:
            return None
        days_out: list[MenuDayReadDTO] = []
        for md in menu.menu_days.all():
            meals_out: list[MenuMealReadDTO] = []
            for meal in md.meals.all():
                dishes = tuple(
                    MenuDishLineDTO(
                        id=x.dish_id,
                        name=x.dish.name,
                        leftovers=x.leftovers,
                    )
                    for x in meal.meal_dishes.all()
                )
                meals_out.append(
                    MenuMealReadDTO(id=meal.id, mealtime=meal.mealtime, dishes=dishes),
                )
            days_out.append(
                MenuDayReadDTO(id=md.id, position=md.position, meals=tuple(meals_out)),
            )
        return MenuDetailDTO(id=menu.id, name=menu.name, days=tuple(days_out))

    def create_menu(
        self,
        *,
        household_id: UUID,
        name: str,
        days: tuple[MenuDayWriteDTO, ...],
    ) -> UUID:
        trimmed_name = (name or "").strip()
        if not trimmed_name:
            raise ValidationError("Menu name is required.")
        menu = Menu.objects.create(household_id=household_id, name=trimmed_name)
        for pos, day in enumerate(days):
            md = MenuDay.objects.create(menu=menu, position=pos)
            for meal in day.meals:
                mt = _normalize_mealtime(meal.mealtime)
                mm = MenuMeal.objects.create(menu_day=md, mealtime=mt)
                for i, entry in enumerate(meal.dishes, start=1):
                    MenuMealDish.objects.create(
                        meal=mm,
                        dish_id=entry.dish_id,
                        position=i,
                        leftovers=entry.leftovers,
                    )
        return menu.id

    def update_menu(
        self,
        *,
        household_id: UUID,
        menu_id: UUID,
        name: str | None,
        days: tuple[MenuDayWriteDTO, ...] | None,
    ) -> None:
        menu = Menu.objects.filter(pk=menu_id, household_id=household_id).first()
        if not menu:
            raise NotFoundError("Menu not found.")
        if name is not None:
            trimmed = name.strip()
            if not trimmed:
                raise ValidationError("Menu name is required.")
            menu.name = trimmed
            menu.save(update_fields=["name"])
        if days is not None:
            menu.menu_days.all().delete()
            for pos, day in enumerate(days):
                md = MenuDay.objects.create(menu=menu, position=pos)
                for meal in day.meals:
                    mt = _normalize_mealtime(meal.mealtime)
                    mm = MenuMeal.objects.create(menu_day=md, mealtime=mt)
                    for i, entry in enumerate(meal.dishes, start=1):
                        MenuMealDish.objects.create(
                            meal=mm,
                            dish_id=entry.dish_id,
                            position=i,
                            leftovers=entry.leftovers,
                        )

    def menu_references_deleted_dish(
        self,
        *,
        household_id: UUID,
        menu_id: UUID,
    ) -> bool:
        return (
            MenuMealDish.objects.filter(
                meal__menu_day__menu_id=menu_id,
                meal__menu_day__menu__household_id=household_id,
            )
            .exclude(dish__deleted_at__isnull=True)
            .exists()
        )

    def strip_dish_from_menus(self, *, household_id: UUID, dish_id: UUID) -> None:
        links = list(
            MenuMealDish.objects.filter(
                dish_id=dish_id,
                meal__menu_day__menu__household_id=household_id,
            ).select_related("meal", "meal__menu_day", "meal__menu_day__menu"),
        )
        for link in links:
            meal = link.meal
            menu_day = meal.menu_day
            menu = menu_day.menu
            link.delete()
            if not MenuMealDish.objects.filter(meal_id=meal.id).exists():
                meal.delete()
                if not MenuMeal.objects.filter(menu_day_id=menu_day.id).exists():
                    menu_day.delete()
                    if not MenuDay.objects.filter(menu_id=menu.id).exists():
                        menu.delete()
