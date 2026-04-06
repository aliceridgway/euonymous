from datetime import date, timedelta

import pytest
from django.db import transaction
from rest_framework import status
from rest_framework.test import APIClient

from meal_planning.infrastructure.orm.models import (
    Dish,
    ScheduledDay,
    ScheduledMeal,
    ScheduledMealDish,
)
from meal_planning.infrastructure.repositories import (
    django_schedule_dish_references_port as schedule_dish_refs,
)
from meal_planning.infrastructure.repositories.django_repertoire_repository import (
    DjangoRepertoireRepository,
)
from tests.factories.household import HouseholdFactory, MemberFactory
from tests.factories.repertoire import DishFactory
from tests.factories.schedule import (
    ScheduledDayFactory,
    ScheduledMealDishFactory,
    ScheduledMealFactory,
)
from tests.factories.user import UserFactory


@pytest.fixture
def api_client():
    return APIClient()


def bearer(api_client: APIClient, user):
    res = api_client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "testpass123"},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    return res.data["access"]


@pytest.mark.django_db
class TestScheduleApi:
    def test_schedule_meal_creates_dish_when_missing(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d0 = date(2026, 4, 10)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            {
                "date": d0.isoformat(),
                "mealtime": "Dinner",
                "dish_name": "  New Curry  ",
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        dish = Dish.objects.filter(household=hh, name="New Curry").first()
        assert dish is not None
        day = ScheduledDay.objects.get(household=hh, date=d0)
        meal = ScheduledMeal.objects.get(day=day, mealtime="Dinner")
        assert ScheduledMealDish.objects.filter(meal=meal, dish=dish).exists()

    def test_schedule_meal_reuses_dish_case_insensitive(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        existing = DishFactory(household=hh, name="Soup")
        d0 = date(2026, 4, 11)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            {
                "date": d0.isoformat(),
                "mealtime": "Lunch",
                "dish_name": "SOUP",
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert Dish.objects.filter(household=hh, deleted_at__isnull=True).count() == 1
        link = ScheduledMealDish.objects.filter(dish=existing).first()
        assert link is not None

    def test_schedule_meal_leftovers_get_and_patch(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d0 = date(2026, 4, 20)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            {
                "date": d0.isoformat(),
                "mealtime": "Dinner",
                "dish_name": "Stew",
                "leftovers": True,
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/?"
            f"start_date={d0.isoformat()}&end_date={d0.isoformat()}",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        dish0 = res.data["days"][0]["meals"][0]["dishes"][0]
        assert dish0["leftovers"] is True
        assert dish0["name"] == "Stew"
        link_id = dish0["scheduled_meal_dish_id"]
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/schedule/meal-dishes/{link_id}/",
            {"leftovers": False},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/?"
            f"start_date={d0.isoformat()}&end_date={d0.isoformat()}",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.data["days"][0]["meals"][0]["dishes"][0]["leftovers"] is False

    def test_patch_scheduled_meal_dish_non_member_404(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        dish = DishFactory(household=hh)
        day = ScheduledDayFactory(household=hh, date=date(2026, 4, 21))
        meal = ScheduledMealFactory(day=day, mealtime="Lunch")
        link = ScheduledMealDishFactory(meal=meal, dish=dish)
        token = bearer(api_client, user)
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/schedule/meal-dishes/{link.id}/",
            {"leftovers": True},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_duplicate_dish_on_same_meal_409(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d0 = date(2026, 4, 12)
        body = {
            "date": d0.isoformat(),
            "mealtime": "Breakfast",
            "dish_name": "Eggs",
        }
        r1 = api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            body,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert r1.status_code == status.HTTP_204_NO_CONTENT
        r2 = api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            body,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert r2.status_code == status.HTTP_409_CONFLICT
        assert r2.data["code"] == "duplicate_dish_on_meal"
        assert "has already been added" in r2.data["detail"]
        assert "Eggs" in r2.data["detail"]

    def test_remove_one_dish_meal_remains(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d1 = DishFactory(household=hh, name="A")
        d2 = DishFactory(household=hh, name="B")
        day = ScheduledDayFactory(household=hh, date=date(2026, 5, 1))
        meal = ScheduledMealFactory(day=day, mealtime="Dinner")
        ScheduledMealDishFactory(meal=meal, dish=d1, position=1)
        ScheduledMealDishFactory(meal=meal, dish=d2, position=2)
        res = api_client.delete(
            f"/api/v1/households/{hh.id}/schedule/meals/{meal.id}/dishes/{d1.id}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert ScheduledMeal.objects.filter(pk=meal.id).exists()
        assert ScheduledMealDish.objects.filter(meal=meal, dish=d2).exists()
        assert not ScheduledMealDish.objects.filter(meal=meal, dish=d1).exists()

    def test_remove_last_dish_deletes_meal_and_day(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d1 = DishFactory(household=hh)
        day = ScheduledDayFactory(household=hh, date=date(2026, 5, 2))
        meal = ScheduledMealFactory(day=day, mealtime="Lunch")
        ScheduledMealDishFactory(meal=meal, dish=d1)
        res = api_client.delete(
            f"/api/v1/households/{hh.id}/schedule/meals/{meal.id}/dishes/{d1.id}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert not ScheduledMeal.objects.filter(pk=meal.id).exists()
        assert not ScheduledDay.objects.filter(pk=day.id).exists()

    def test_get_schedule_range_grouping_and_mealtime_order(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d0 = date(2026, 6, 1)
        dish = DishFactory(household=hh, name="Pasta")
        api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            {
                "date": d0.isoformat(),
                "mealtime": "Dinner",
                "dish_name": dish.name,
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        api_client.post(
            f"/api/v1/households/{hh.id}/schedule/meals/",
            {
                "date": d0.isoformat(),
                "mealtime": "Breakfast",
                "dish_name": dish.name,
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        start = (d0 - timedelta(days=1)).isoformat()
        end = (d0 + timedelta(days=1)).isoformat()
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/?start_date={start}&end_date={end}",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        days = res.data["days"]
        assert len(days) == 1
        assert days[0]["date"] == d0.isoformat()
        mt = [m["mealtime"] for m in days[0]["meals"]]
        assert mt == sorted(mt)
        assert mt[0] == "Breakfast"
        assert mt[1] == "Dinner"

    def test_non_member_schedule_404(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        token = bearer(api_client, user)
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/?start_date=2026-01-01&end_date=2026-01-02",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestRemoveDishWithScheduleReferences:
    def test_remove_dish_requires_confirm_when_scheduled(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        dish = DishFactory(household=hh, name="Scheduled One")
        day = ScheduledDayFactory(household=hh, date=date(2026, 7, 1))
        meal = ScheduledMealFactory(day=day, mealtime="Dinner")
        ScheduledMealDishFactory(meal=meal, dish=dish)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{dish.id}/remove/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_409_CONFLICT
        assert res.data["code"] == "remove_dish_confirmation_required"
        assert Dish.objects.filter(pk=dish.id).exists()

    def test_remove_dish_confirm_strips_schedule_and_soft_deletes(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        dish = DishFactory(household=hh, name="Gone")
        day = ScheduledDayFactory(household=hh, date=date(2026, 7, 2))
        meal = ScheduledMealFactory(day=day, mealtime="Dinner")
        ScheduledMealDishFactory(meal=meal, dish=dish)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{dish.id}/remove/",
            {"confirm_strip_menu_and_schedule": True},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert Dish.all_objects.get(pk=dish.id).deleted_at is not None
        assert not ScheduledMealDish.objects.filter(dish_id=dish.id).exists()
        assert not ScheduledMeal.objects.filter(pk=meal.id).exists()
        assert not ScheduledDay.objects.filter(pk=day.id).exists()


@pytest.mark.django_db
class TestStripScheduleReferencesUseCase:
    def test_strip_matches_remove_dish_from_meal_cascade(self):
        hh = HouseholdFactory()
        dish = DishFactory(household=hh)
        day = ScheduledDayFactory(household=hh, date=date(2026, 8, 1))
        meal = ScheduledMealFactory(day=day, mealtime="Tea")
        ScheduledMealDishFactory(meal=meal, dish=dish)
        port = schedule_dish_refs.DjangoScheduleDishReferencesPort()
        repo = DjangoRepertoireRepository()
        with transaction.atomic():
            port.strip_references(household_id=hh.id, dish_id=dish.id)
            repo.soft_delete_dish(household_id=hh.id, dish_id=dish.id)
        assert not ScheduledMealDish.objects.filter(dish_id=dish.id).exists()
        assert Dish.all_objects.get(pk=dish.id).deleted_at is not None
