"""Repertoire API: dishes, recipe metadata, recipe lines."""

from uuid import UUID

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from meal_planning.application.use_cases import household as household_uc
from meal_planning.application.use_cases import repertoire as repertoire_uc
from meal_planning.domain.exceptions import DomainError
from meal_planning.domain.exceptions import ValidationError as DomainValidationError
from meal_planning.infrastructure.repositories import (
    django_schedule_dish_references_port as schedule_dish_refs,
)
from meal_planning.infrastructure.repositories.django_household_repository import (
    DjangoHouseholdRepository,
)
from meal_planning.infrastructure.repositories.django_menu_dish_references_port import (
    DjangoMenuDishReferencesPort,
)
from meal_planning.infrastructure.repositories.django_repertoire_repository import (
    DjangoRepertoireRepository,
)
from meal_planning.interfaces.api.domain_errors import domain_error_response
from meal_planning.interfaces.api.openapi_schema import (
    DishDetailResponseSerializer,
    DishNameIdSerializer,
    DomainErrorSerializer,
    IdResponseSerializer,
    RecipeItemCreatedSerializer,
)
from meal_planning.interfaces.api.serializers import (
    AddRecipeItemSerializer,
    CreateDishSerializer,
    RecipePatchSerializer,
    RemoveDishSerializer,
    UpdateDishSerializer,
    UpdateRecipeItemSerializer,
)


def _household_repo() -> DjangoHouseholdRepository:
    return DjangoHouseholdRepository()


def _repertoire_repo() -> DjangoRepertoireRepository:
    return DjangoRepertoireRepository()


def _schedule_port() -> schedule_dish_refs.DjangoScheduleDishReferencesPort:
    return schedule_dish_refs.DjangoScheduleDishReferencesPort()


def _menu_port() -> DjangoMenuDishReferencesPort:
    return DjangoMenuDishReferencesPort()


def _membership_or_404(request, household_id: UUID):
    return household_uc.get_membership(
        _household_repo(),
        user_id=request.user.pk,
        household_id=household_id,
    )


def _dish_detail_payload(detail):
    return {
        "id": str(detail.id),
        "name": detail.name,
        "recipe": {
            "method": detail.method,
            "url": detail.url or None,
            "items": [
                {
                    "id": str(li.id),
                    "ingredient_id": str(li.ingredient_id),
                    "ingredient_name": li.ingredient_name,
                    "quantity": li.quantity,
                    "unit": li.unit,
                    "position": li.position,
                }
                for li in detail.items
            ],
        },
    }


@extend_schema(
    responses={200: DishNameIdSerializer(many=True)},
    methods=["GET"],
)
@extend_schema(
    request=CreateDishSerializer,
    responses={
        201: IdResponseSerializer,
        400: DomainErrorSerializer,
        409: DomainErrorSerializer,
    },
    methods=["POST"],
)
class DishListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        rows = repertoire_uc.list_dishes(_repertoire_repo(), household_id=hid)
        return Response([{"id": str(r.id), "name": r.name} for r in rows])

    def post(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = CreateDishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            did = repertoire_uc.create_dish(
                _repertoire_repo(),
                household_id=hid,
                name=ser.validated_data["name"],
            )
        except DomainValidationError as e:
            return domain_error_response(e)
        except DomainError as e:
            return domain_error_response(e)
        return Response({"id": str(did)}, status=status.HTTP_201_CREATED)


@extend_schema(
    responses={200: DishDetailResponseSerializer},
    methods=["GET"],
)
@extend_schema(
    request=UpdateDishSerializer,
    responses={
        200: DishDetailResponseSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
        409: DomainErrorSerializer,
    },
    methods=["PATCH"],
)
class DishDetailUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            did = UUID(str(dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        detail = repertoire_uc.get_dish_detail(
            _repertoire_repo(),
            household_id=hid,
            dish_id=did,
        )
        if not detail:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(_dish_detail_payload(detail))

    def patch(self, request, household_id, dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            did = UUID(str(dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = UpdateDishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            repertoire_uc.update_dish_name(
                _repertoire_repo(),
                household_id=hid,
                dish_id=did,
                name=ser.validated_data["name"],
            )
        except DomainError as e:
            return domain_error_response(e)
        detail = repertoire_uc.get_dish_detail(
            _repertoire_repo(),
            household_id=hid,
            dish_id=did,
        )
        if not detail:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(_dish_detail_payload(detail))


@extend_schema(
    request=RemoveDishSerializer,
    responses={
        204: None,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
        409: DomainErrorSerializer,
    },
)
class DishRemoveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            did = UUID(str(dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = RemoveDishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                repertoire_uc.remove_dish(
                    _repertoire_repo(),
                    _schedule_port(),
                    _menu_port(),
                    household_id=hid,
                    dish_id=did,
                    confirm_strip_menu_and_schedule=ser.validated_data[
                        "confirm_strip_menu_and_schedule"
                    ],
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    request=RecipePatchSerializer,
    responses={
        200: DishDetailResponseSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
)
class RecipePatchView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, household_id, dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            did = UUID(str(dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = RecipePatchSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            if "method" in data:
                repertoire_uc.set_recipe_method(
                    _repertoire_repo(),
                    household_id=hid,
                    dish_id=did,
                    method=data["method"],
                )
            if "url" in data:
                url_val = data["url"]
                repertoire_uc.set_recipe_url(
                    _repertoire_repo(),
                    household_id=hid,
                    dish_id=did,
                    url=None if url_val in (None, "") else url_val,
                )
        except DomainError as e:
            return domain_error_response(e)
        detail = repertoire_uc.get_dish_detail(
            _repertoire_repo(),
            household_id=hid,
            dish_id=did,
        )
        if not detail:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(_dish_detail_payload(detail))


@extend_schema(
    request=AddRecipeItemSerializer,
    responses={
        201: RecipeItemCreatedSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
)
class RecipeItemCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            did = UUID(str(dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = AddRecipeItemSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            rid = repertoire_uc.add_recipe_item(
                _repertoire_repo(),
                household_id=hid,
                dish_id=did,
                ingredient_name=v["ingredient_name"],
                quantity=v.get("quantity"),
                unit=v.get("unit"),
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response({"id": str(rid)}, status=status.HTTP_201_CREATED)


@extend_schema(
    request=UpdateRecipeItemSerializer,
    responses={
        204: None,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
    methods=["PATCH"],
)
@extend_schema(
    responses={
        204: None,
        404: DomainErrorSerializer,
    },
    methods=["DELETE"],
)
class RecipeItemUpdateDestroyView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, household_id, recipe_item_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            riid = UUID(str(recipe_item_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = UpdateRecipeItemSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        raw = ser.initial_data
        if not isinstance(raw, dict):
            return Response(status=status.HTTP_400_BAD_REQUEST)
        v = ser.validated_data
        try:
            repertoire_uc.update_recipe_item(
                _repertoire_repo(),
                household_id=hid,
                recipe_item_id=riid,
                ingredient_name=v.get("ingredient_name"),
                set_ingredient_name="ingredient_name" in raw,
                quantity=v.get("quantity") if "quantity" in raw else None,
                set_quantity="quantity" in raw,
                unit=v.get("unit") if "unit" in raw else None,
                set_unit="unit" in raw,
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, household_id, recipe_item_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            riid = UUID(str(recipe_item_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            repertoire_uc.remove_recipe_item(
                _repertoire_repo(),
                household_id=hid,
                recipe_item_id=riid,
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)
