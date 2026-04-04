from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import transaction
from rest_framework import status
from rest_framework.test import APIClient

from meal_planning.application.use_cases import repertoire as repertoire_uc
from meal_planning.domain.exceptions import RemoveDishReferencesRequireConfirmation
from meal_planning.infrastructure.orm.models import (
    Dish,
    Ingredient,
    MemberRole,
    RecipeItem,
)
from meal_planning.infrastructure.repositories.django_repertoire_repository import (
    DjangoRepertoireRepository,
)
from tests.factories.household import HouseholdFactory, MemberFactory
from tests.factories.repertoire import DishFactory, IngredientFactory, RecipeItemFactory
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


class ObservingDishRefPort:
    def __init__(self, *, has_refs: bool = False):
        self.has_refs = has_refs
        self.strip_calls: list[tuple] = []

    def has_references(self, *, household_id, dish_id):
        return self.has_refs

    def strip_references(self, *, household_id, dish_id):
        self.strip_calls.append((household_id, dish_id))


@pytest.mark.django_db
class TestDishApi:
    def test_create_list_detail(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh, role=MemberRole.MEMBER)
        token = bearer(api_client, user)

        cre = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/",
            {"name": "Lasagna"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert cre.status_code == status.HTTP_201_CREATED
        did = cre.data["id"]

        lst = api_client.get(
            f"/api/v1/households/{hh.id}/dishes/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert lst.status_code == status.HTTP_200_OK
        assert len(lst.data) == 1
        assert lst.data[0]["name"] == "Lasagna"

        det = api_client.get(
            f"/api/v1/households/{hh.id}/dishes/{did}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert det.status_code == status.HTTP_200_OK
        assert det.data["name"] == "Lasagna"
        assert det.data["recipe"]["method"] == ""
        assert det.data["recipe"]["items"] == []

    def test_duplicate_dish_name_case_insensitive_conflict(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        api_client.post(
            f"/api/v1/households/{hh.id}/dishes/",
            {"name": "Pasta"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/",
            {"name": "PASTA"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_409_CONFLICT
        assert res.data["code"] == "duplicate_dish_name"

    def test_non_member_sees_404_on_dishes(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        token = bearer(api_client, user)
        res = api_client.get(
            f"/api/v1/households/{hh.id}/dishes/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_dish_name(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh, name="A")
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/",
            {"name": "B"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.data["name"] == "B"

    def test_recipe_patch_method_and_url(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh, name="Soup")
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/recipe/",
            {"method": "Simmer.", "url": "https://example.com/r"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.data["recipe"]["method"] == "Simmer."
        assert res.data["recipe"]["url"] == "https://example.com/r"

        clear = api_client.patch(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/recipe/",
            {"method": None, "url": ""},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert clear.status_code == status.HTTP_200_OK
        assert clear.data["recipe"]["method"] == ""
        assert clear.data["recipe"]["url"] is None

    def test_add_recipe_item_creates_and_reuses_ingredient(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh, name="Salad")
        for _ in range(2):
            r = api_client.post(
                f"/api/v1/households/{hh.id}/dishes/{d.id}/recipe-items/",
                {"ingredient_name": "Tomato", "quantity": "1", "unit": "whole"},
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            assert r.status_code == status.HTTP_201_CREATED
        tomato = Ingredient.objects.filter(household=hh, name__iexact="Tomato")
        assert tomato.count() == 1
        det = api_client.get(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert len(det.data["recipe"]["items"]) == 2
        assert all(
            x["ingredient_name"] == "Tomato" for x in det.data["recipe"]["items"]
        )

    def test_update_recipe_item_new_ingredient_name(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh)
        ing = IngredientFactory(household=hh, name="Old")
        ri = RecipeItemFactory(recipe=d.recipe, ingredient=ing)
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/recipe-items/{ri.id}/",
            {"ingredient_name": "New Spice"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert Ingredient.objects.filter(household=hh, name="New Spice").exists()

    def test_invalid_quantity_rejected(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/recipe-items/",
            {"ingredient_name": "X", "quantity": "0"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST
        assert res.data["code"] == "invalid_quantity"

    def test_remove_recipe_item(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh)
        ing = IngredientFactory(household=hh)
        ri = RecipeItemFactory(recipe=d.recipe, ingredient=ing)
        res = api_client.delete(
            f"/api/v1/households/{hh.id}/recipe-items/{ri.id}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert not RecipeItem.objects.filter(pk=ri.id).exists()

    def test_remove_dish_without_confirm_when_no_refs(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/remove/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert Dish.all_objects.get(pk=d.id).deleted_at is not None

    def test_soft_deleted_hidden_from_list(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh)
        api_client.post(
            f"/api/v1/households/{hh.id}/dishes/{d.id}/remove/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        lst = api_client.get(
            f"/api/v1/households/{hh.id}/dishes/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert lst.data == []


@pytest.mark.django_db
class TestRemoveDishUseCaseWithFakePorts:
    def test_requires_confirmation_when_references_exist(self):
        hh = HouseholdFactory()
        d = DishFactory(household=hh)
        repo = DjangoRepertoireRepository()
        sched = ObservingDishRefPort(has_refs=True)
        menu = ObservingDishRefPort(has_refs=False)
        with pytest.raises(RemoveDishReferencesRequireConfirmation):
            with transaction.atomic():
                repertoire_uc.remove_dish(
                    repo,
                    sched,
                    menu,
                    household_id=hh.id,
                    dish_id=d.id,
                    confirm_strip_menu_and_schedule=False,
                )
        assert Dish.objects.filter(pk=d.id).exists()
        assert sched.strip_calls == []

    def test_confirm_strips_and_soft_deletes(self):
        hh = HouseholdFactory()
        d = DishFactory(household=hh)
        repo = DjangoRepertoireRepository()
        sched = ObservingDishRefPort(has_refs=True)
        menu = ObservingDishRefPort(has_refs=True)
        with transaction.atomic():
            repertoire_uc.remove_dish(
                repo,
                sched,
                menu,
                household_id=hh.id,
                dish_id=d.id,
                confirm_strip_menu_and_schedule=True,
            )
        assert sched.strip_calls == [(hh.id, d.id)]
        assert menu.strip_calls == [(hh.id, d.id)]
        assert Dish.all_objects.get(pk=d.id).deleted_at is not None

    def test_no_strip_calls_when_no_references(self):
        hh = HouseholdFactory()
        d = DishFactory(household=hh)
        repo = DjangoRepertoireRepository()
        sched = ObservingDishRefPort(has_refs=False)
        menu = ObservingDishRefPort(has_refs=False)
        with transaction.atomic():
            repertoire_uc.remove_dish(
                repo,
                sched,
                menu,
                household_id=hh.id,
                dish_id=d.id,
                confirm_strip_menu_and_schedule=False,
            )
        assert sched.strip_calls == []
        assert menu.strip_calls == []


@pytest.mark.django_db
class TestRepertoireEdgeCases:
    def test_recipe_item_wrong_household_404(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        other = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=other)
        ing = IngredientFactory(household=other)
        ri = RecipeItemFactory(recipe=d.recipe, ingredient=ing)
        res = api_client.delete(
            f"/api/v1/households/{hh.id}/recipe-items/{ri.id}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_detail_unknown_dish_404(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        res = api_client.get(
            f"/api/v1/households/{hh.id}/dishes/{uuid4()}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_clear_quantity_via_patch(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh)
        token = bearer(api_client, user)
        d = DishFactory(household=hh)
        ing = IngredientFactory(household=hh)
        ri = RecipeItemFactory(
            recipe=d.recipe,
            ingredient=ing,
            quantity=Decimal("2"),
        )
        res = api_client.patch(
            f"/api/v1/households/{hh.id}/recipe-items/{ri.id}/",
            {"quantity": None},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_204_NO_CONTENT
        ri.refresh_from_db()
        assert ri.quantity is None
