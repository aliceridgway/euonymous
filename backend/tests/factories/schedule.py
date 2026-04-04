from datetime import date, timedelta

import factory

from meal_planning.infrastructure.orm.models import (
    ScheduledDay,
    ScheduledMeal,
    ScheduledMealDish,
)

from .household import HouseholdFactory
from .repertoire import DishFactory


class ScheduledDayFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ScheduledDay

    household = factory.SubFactory(HouseholdFactory)
    date = factory.Sequence(lambda n: date(2026, 1, 1) + timedelta(days=n))


class ScheduledMealFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ScheduledMeal

    day = factory.SubFactory(ScheduledDayFactory)
    mealtime = "Dinner"


class ScheduledMealDishFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ScheduledMealDish

    meal = factory.SubFactory(ScheduledMealFactory)
    dish = factory.LazyAttribute(lambda o: DishFactory(household=o.meal.day.household))
    position = factory.Sequence(lambda n: n)
