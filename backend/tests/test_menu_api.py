from datetime import date

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from meal_planning.infrastructure.orm.models import Menu, MenuDay, MenuMealDish
from tests.factories.household import HouseholdFactory, MemberFactory
from tests.factories.menu import (
    MenuDayFactory,
    MenuFactory,
    MenuMealDishFactory,
    MenuMealFactory,
)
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


def _menu_days_payload(d1, d2, mealtime="Dinner"):
    return {
        "name": "Week A",
        "days": [
            {
                "meals": [
                    {
                        "mealtime": mealtime,
                        "dish_ids": [str(d1.id)],
                    },
                ],
            },
            {
                "meals": [
                    {
                        "mealtime": "Lunch",
                        "dish_ids": [str(d2.id)],
                    },
                ],
            },
        ],
    }


@pytest.mark.django_db
class TestMenuApi:
    def test_create_menu_happy_path(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d1 = DishFactory(household=hh, name="A")
        d2 = DishFactory(household=hh, name="B")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            _menu_days_payload(d1, d2),
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        mid = res.data["id"]
        assert Menu.objects.filter(pk=mid, household=hh).exists()
        assert MenuDay.objects.filter(menu_id=mid).count() == 2

    def test_create_menu_rejects_foreign_dish(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        other = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d_other = DishFactory(household=other)
        d_own = DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        body = {
            "name": "Bad",
            "days": [
                {
                    "meals": [
                        {
                            "mealtime": "Dinner",
                            "dish_ids": [str(d_own.id), str(d_other.id)],
                        },
                    ],
                },
            ],
        }
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            body,
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST
        assert res.data.get("code") == "validation_error"

    def test_create_menu_rejects_duplicate_mealtime_same_day(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        body = {
            "name": "Dup",
            "days": [
                {
                    "meals": [
                        {"mealtime": "Dinner", "dish_ids": [str(d.id)]},
                        {"mealtime": "dinner", "dish_ids": [str(d.id)]},
                    ],
                },
            ],
        }
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            body,
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_menu_rejects_duplicate_dish_same_meal(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        body = {
            "name": "Dup dish",
            "days": [
                {
                    "meals": [
                        {
                            "mealtime": "Dinner",
                            "dish_ids": [str(d.id), str(d.id)],
                        },
                    ],
                },
            ],
        }
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            body,
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_and_detail(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        menu = MenuFactory(household=hh, name="Listed")
        md = MenuDayFactory(menu=menu, position=0)
        mm = MenuMealFactory(menu_day=md, mealtime="Breakfast")
        MenuMealDishFactory(meal=mm, dish=d, position=1)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.get(f"/api/v1/households/{hh.id}/menus/")
        assert res.status_code == status.HTTP_200_OK
        assert len(res.data) == 1
        assert res.data[0]["day_count"] == 1
        res = api_client.get(f"/api/v1/households/{hh.id}/menus/{menu.id}/")
        assert res.status_code == status.HTTP_200_OK
        assert res.data["name"] == "Listed"
        assert len(res.data["days"]) == 1
        assert res.data["days"][0]["meals"][0]["dishes"][0]["name"] == d.name
        assert res.data["days"][0]["meals"][0]["dishes"][0]["leftovers"] is False

    def test_create_menu_with_dishes_leftovers(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            {
                "name": "Lefty",
                "days": [
                    {
                        "meals": [
                            {
                                "mealtime": "Dinner",
                                "dishes": [
                                    {"dish_id": str(d.id), "leftovers": True},
                                ],
                            },
                        ],
                    },
                ],
            },
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        mid = res.data["id"]
        row = MenuMealDish.objects.get(dish=d)
        assert row.leftovers is True
        res = api_client.get(f"/api/v1/households/{hh.id}/menus/{mid}/")
        assert res.data["days"][0]["meals"][0]["dishes"][0]["leftovers"] is True

    def test_create_menu_rejects_dish_ids_and_dishes_together(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            {
                "name": "Bad",
                "days": [
                    {
                        "meals": [
                            {
                                "mealtime": "Dinner",
                                "dish_ids": [str(d.id)],
                                "dishes": [{"dish_id": str(d.id)}],
                            },
                        ],
                    },
                ],
            },
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_patch_rename(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        menu = MenuFactory(household=hh, name="Old")
        md = MenuDayFactory(menu=menu, position=0)
        mm = MenuMealFactory(menu_day=md)
        MenuMealDishFactory(meal=mm, dish=d)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/menus/{menu.id}/",
            {"name": "New"},
            format="json",
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.data["name"] == "New"

    def test_apply_empty_range_writes_schedule(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        cr = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            {
                "name": "One day",
                "days": [
                    {
                        "meals": [
                            {"mealtime": "Dinner", "dish_ids": [str(d.id)]},
                        ],
                    },
                ],
            },
            format="json",
        )
        mid = cr.data["id"]
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/{mid}/apply/",
            {"start_date": "2026-06-01", "overwrite_existing": False},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/",
            {"start_date": "2026-06-01", "end_date": "2026-06-01"},
        )
        assert res.status_code == status.HTTP_200_OK
        assert len(res.data["days"]) == 1
        assert res.data["days"][0]["date"] == "2026-06-01"
        names = [x["name"] for x in res.data["days"][0]["meals"][0]["dishes"]]
        assert names == [d.name]
        assert res.data["days"][0]["meals"][0]["dishes"][0]["leftovers"] is False

    def test_apply_menu_copies_leftovers_to_schedule(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d = DishFactory(household=hh, name="Chili")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        cr = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            {
                "name": "Left menu",
                "days": [
                    {
                        "meals": [
                            {
                                "mealtime": "Dinner",
                                "dishes": [
                                    {"dish_id": str(d.id), "leftovers": True},
                                ],
                            },
                        ],
                    },
                ],
            },
            format="json",
        )
        mid = cr.data["id"]
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/{mid}/apply/",
            {"start_date": "2026-06-10", "overwrite_existing": False},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/",
            {"start_date": "2026-06-10", "end_date": "2026-06-10"},
        )
        assert res.data["days"][0]["meals"][0]["dishes"][0]["leftovers"] is True

    def test_apply_conflict_without_overwrite(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d1 = DishFactory(household=hh, name="M1")
        d2 = DishFactory(household=hh, name="M2")
        day = ScheduledDayFactory(household=hh, date=date(2026, 9, 1))
        meal = ScheduledMealFactory(day=day, mealtime="Tea")
        ScheduledMealDishFactory(meal=meal, dish=d1)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        cr = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            {
                "name": "Apply",
                "days": [
                    {"meals": [{"mealtime": "Dinner", "dish_ids": [str(d2.id)]}]},
                ],
            },
            format="json",
        )
        mid = cr.data["id"]
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/{mid}/apply/",
            {"start_date": "2026-09-01", "overwrite_existing": False},
            format="json",
        )
        assert res.status_code == status.HTTP_409_CONFLICT
        assert res.data.get("code") == "apply_menu_range_not_empty"
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/",
            {"start_date": "2026-09-01", "end_date": "2026-09-01"},
        )
        assert res.data["days"][0]["meals"][0]["mealtime"] == "Tea"

    def test_apply_overwrite_replaces_range(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        d_old = DishFactory(household=hh, name="Old")
        d_new = DishFactory(household=hh, name="New")
        day = ScheduledDayFactory(household=hh, date=date(2026, 10, 1))
        meal = ScheduledMealFactory(day=day, mealtime="Lunch")
        ScheduledMealDishFactory(meal=meal, dish=d_old)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        cr = api_client.post(
            f"/api/v1/households/{hh.id}/menus/",
            {
                "name": "Replace",
                "days": [
                    {"meals": [{"mealtime": "Dinner", "dish_ids": [str(d_new.id)]}]},
                ],
            },
            format="json",
        )
        mid = cr.data["id"]
        res = api_client.post(
            f"/api/v1/households/{hh.id}/menus/{mid}/apply/",
            {"start_date": "2026-10-01", "overwrite_existing": True},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        res = api_client.get(
            f"/api/v1/households/{hh.id}/schedule/",
            {"start_date": "2026-10-01", "end_date": "2026-10-01"},
        )
        m0 = res.data["days"][0]["meals"][0]
        assert m0["mealtime"] == "Dinner"
        assert m0["dishes"][0]["name"] == "New"

    def test_non_member_404(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        DishFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.get(f"/api/v1/households/{hh.id}/menus/")
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_remove_dish_on_menu_requires_confirm(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        dish = DishFactory(household=hh, name="OnMenu")
        menu = MenuFactory(household=hh)
        md = MenuDayFactory(menu=menu, position=0)
        mm = MenuMealFactory(menu_day=md)
        MenuMealDishFactory(meal=mm, dish=dish)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{dish.id}/remove/",
            {"confirm_strip_menu_and_schedule": False},
            format="json",
        )
        assert res.status_code == status.HTTP_409_CONFLICT
        assert res.data.get("code") == "remove_dish_confirmation_required"

    def test_remove_dish_on_menu_strips_and_soft_deletes(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        dish = DishFactory(household=hh, name="StripMe")
        menu = MenuFactory(household=hh)
        md = MenuDayFactory(menu=menu, position=0)
        mm = MenuMealFactory(menu_day=md)
        MenuMealDishFactory(meal=mm, dish=dish)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{dish.id}/remove/",
            {"confirm_strip_menu_and_schedule": True},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        dish.refresh_from_db()
        assert dish.deleted_at is not None
        assert not Menu.objects.filter(pk=menu.id).exists()
