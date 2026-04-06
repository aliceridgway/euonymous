from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from meal_planning.infrastructure.orm.models import ShoppingListItem
from tests.factories.household import HouseholdFactory, MemberFactory
from tests.factories.repertoire import DishFactory, IngredientFactory, RecipeItemFactory
from tests.factories.schedule import (
    ScheduledDayFactory,
    ScheduledMealDishFactory,
    ScheduledMealFactory,
)
from tests.factories.shopping_list import ShoppingListFactory, ShoppingListItemFactory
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
class TestShoppingListApi:
    def test_create_and_list_summaries(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/",
            {"name": "Groceries"},
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        lid = res.data["id"]
        res = api_client.get(f"/api/v1/households/{hh.id}/shopping-lists/")
        assert res.status_code == status.HTTP_200_OK
        assert len(res.data) == 1
        assert res.data[0]["id"] == lid
        assert res.data[0]["name"] == "Groceries"
        assert res.data[0]["item_count"] == 0
        assert "updated_at" in res.data[0]

    def test_add_item_merges_same_name_and_unit(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/items/",
            {"name": "Milk", "quantity": "1", "unit": ""},
            format="json",
        )
        api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/items/",
            {"name": "  Milk  ", "quantity": "2"},
            format="json",
        )
        res = api_client.get(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/",
        )
        assert res.status_code == status.HTTP_200_OK
        assert len(res.data["items"]) == 1
        assert res.data["items"][0]["name"] == "Milk"
        assert Decimal(res.data["items"][0]["quantity"]) == Decimal("3")
        assert res.data["items"][0]["unit"] is None

    def test_add_item_defaults_quantity_one(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/items/",
            {"name": "Eggs"},
            format="json",
        )
        res = api_client.get(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/",
        )
        assert Decimal(res.data["items"][0]["quantity"]) == Decimal("1")

    def test_import_consolidates_occurrences_and_existing_lines(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        dish = DishFactory(household=hh, name="Curry")
        ing = IngredientFactory(household=hh, name="Rice")
        RecipeItemFactory(
            recipe=dish.recipe,
            ingredient=ing,
            quantity=Decimal("2"),
            unit=None,
        )
        day = ScheduledDayFactory(household=hh, date=date(2026, 3, 1))
        m1 = ScheduledMealFactory(day=day, mealtime="Lunch")
        m2 = ScheduledMealFactory(day=day, mealtime="Dinner")
        ScheduledMealDishFactory(meal=m1, dish=dish, position=0)
        ScheduledMealDishFactory(meal=m2, dish=dish, position=0)
        sl = ShoppingListFactory(household=hh)
        ShoppingListItemFactory(
            shopping_list=sl,
            name="Rice",
            quantity=Decimal("1"),
            unit=None,
        )
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/import-schedule/",
            {"start_date": "2026-03-01", "end_date": "2026-03-01"},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        detail = api_client.get(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/",
        ).data
        assert len(detail["items"]) == 1
        assert Decimal(detail["items"][0]["quantity"]) == Decimal("5")

    def test_import_skips_leftovers_occurrence(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        dish = DishFactory(household=hh, name="Curry")
        ing = IngredientFactory(household=hh, name="Rice")
        RecipeItemFactory(
            recipe=dish.recipe,
            ingredient=ing,
            quantity=Decimal("2"),
            unit=None,
        )
        day = ScheduledDayFactory(household=hh, date=date(2026, 3, 10))
        m1 = ScheduledMealFactory(day=day, mealtime="Lunch")
        m2 = ScheduledMealFactory(day=day, mealtime="Dinner")
        ScheduledMealDishFactory(meal=m1, dish=dish, position=0, leftovers=True)
        ScheduledMealDishFactory(meal=m2, dish=dish, position=0, leftovers=False)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/import-schedule/",
            {"start_date": "2026-03-10", "end_date": "2026-03-10"},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        detail = api_client.get(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/",
        ).data
        assert len(detail["items"]) == 1
        assert Decimal(detail["items"][0]["quantity"]) == Decimal("2")

    def test_import_all_leftovers_no_recipe_lines(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        dish = DishFactory(household=hh)
        ing = IngredientFactory(household=hh, name="Pepper")
        RecipeItemFactory(recipe=dish.recipe, ingredient=ing, quantity=Decimal("1"))
        day = ScheduledDayFactory(household=hh, date=date(2026, 3, 11))
        meal = ScheduledMealFactory(day=day)
        ScheduledMealDishFactory(meal=meal, dish=dish, leftovers=True)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/import-schedule/",
            {"start_date": "2026-03-11", "end_date": "2026-03-11"},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        detail = api_client.get(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/",
        ).data
        assert len(detail["items"]) == 0

    def test_import_missing_recipe_quantity_defaults_to_one(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        dish = DishFactory(household=hh)
        ing = IngredientFactory(household=hh, name="Salt")
        RecipeItemFactory(
            recipe=dish.recipe,
            ingredient=ing,
            quantity=None,
            unit=None,
        )
        day = ScheduledDayFactory(household=hh, date=date(2026, 4, 1))
        meal = ScheduledMealFactory(day=day)
        ScheduledMealDishFactory(meal=meal, dish=dish)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/import-schedule/",
            {"start_date": "2026-04-01", "end_date": "2026-04-01"},
            format="json",
        )
        detail = api_client.get(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/",
        ).data
        assert len(detail["items"]) == 1
        assert Decimal(detail["items"][0]["quantity"]) == Decimal("1")

    def test_update_item_merges_on_duplicate_key(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        sl = ShoppingListFactory(household=hh)
        ShoppingListItemFactory(
            shopping_list=sl,
            name="Sugar",
            quantity=Decimal("1"),
            unit=None,
        )
        b = ShoppingListItemFactory(
            shopping_list=sl,
            name="Other",
            quantity=Decimal("3"),
            unit=None,
        )
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/shopping-list-items/{b.id}/",
            {"name": "Sugar"},
            format="json",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert ShoppingListItem.objects.filter(shopping_list=sl).count() == 1
        row = ShoppingListItem.objects.get(shopping_list=sl)
        assert row.name == "Sugar"
        assert row.quantity == Decimal("4")

    def test_non_member_get_lists_404(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.get(f"/api/v1/households/{hh.id}/shopping-lists/")
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_import_invalid_date_range(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/import-schedule/",
            {"start_date": "2026-06-02", "end_date": "2026-06-01"},
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST
        assert res.data["code"] == "validation_error"

    def test_add_item_rejects_non_positive_quantity(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        sl = ShoppingListFactory(household=hh)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {bearer(api_client, user)}")
        res = api_client.post(
            f"/api/v1/households/{hh.id}/shopping-lists/{sl.id}/items/",
            {"name": "X", "quantity": "0"},
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST
        assert res.data["code"] == "invalid_quantity"
