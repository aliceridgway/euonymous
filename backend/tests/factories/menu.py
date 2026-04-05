import factory

from meal_planning.infrastructure.orm.models import (
    Menu,
    MenuDay,
    MenuMeal,
    MenuMealDish,
)

from .household import HouseholdFactory
from .repertoire import DishFactory


class MenuFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Menu

    household = factory.SubFactory(HouseholdFactory)
    name = factory.Sequence(lambda n: f"Menu {n}")


class MenuDayFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MenuDay

    menu = factory.SubFactory(MenuFactory)
    position = factory.Sequence(lambda n: n)


class MenuMealFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MenuMeal

    menu_day = factory.SubFactory(MenuDayFactory)
    mealtime = "Dinner"


class MenuMealDishFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MenuMealDish

    meal = factory.SubFactory(MenuMealFactory)
    dish = factory.LazyAttribute(
        lambda o: DishFactory(household=o.meal.menu_day.menu.household),
    )
    position = 1
