"""Household shopping list API."""

from uuid import UUID

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from meal_planning.application.use_cases import household as household_uc
from meal_planning.application.use_cases import shopping_list as shopping_uc
from meal_planning.domain.exceptions import DomainError
from meal_planning.infrastructure.repositories.django_household_repository import (
    DjangoHouseholdRepository,
)
from meal_planning.infrastructure.repositories.django_repertoire_repository import (
    DjangoRepertoireRepository,
)
from meal_planning.infrastructure.repositories.django_schedule_repository import (
    DjangoScheduleRepository,
)
from meal_planning.infrastructure.repositories.django_shopping_list_repository import (
    DjangoShoppingListRepository,
)
from meal_planning.interfaces.api.domain_errors import domain_error_response
from meal_planning.interfaces.api.openapi_schema import (
    DomainErrorSerializer,
    IdResponseSerializer,
    ShoppingListDetailResponseSerializer,
    ShoppingListSummarySerializer,
)
from meal_planning.interfaces.api.serializers import (
    AddShoppingListItemSerializer,
    CreateShoppingListSerializer,
    ImportScheduleToShoppingListSerializer,
    PatchShoppingListSerializer,
    UpdateShoppingListItemSerializer,
)


def _shopping_repo() -> DjangoShoppingListRepository:
    return DjangoShoppingListRepository()


def _schedule_repo() -> DjangoScheduleRepository:
    return DjangoScheduleRepository()


def _repertoire_repo() -> DjangoRepertoireRepository:
    return DjangoRepertoireRepository()


def _household_repo() -> DjangoHouseholdRepository:
    return DjangoHouseholdRepository()


def _membership_or_404(request, household_id: UUID):
    return household_uc.get_membership(
        _household_repo(),
        user_id=request.user.pk,
        household_id=household_id,
    )


def _list_summary_row(r):
    return {
        "id": str(r.id),
        "name": r.name,
        "item_count": r.item_count,
        "updated_at": r.updated_at.isoformat(),
    }


def _list_detail_payload(d):
    return {
        "id": str(d.id),
        "name": d.name,
        "updated_at": d.updated_at.isoformat(),
        "items": [
            {
                "id": str(i.id),
                "name": i.name,
                "quantity": str(i.quantity),
                "unit": i.unit,
            }
            for i in d.items
        ],
    }


@extend_schema(
    responses={200: ShoppingListSummarySerializer(many=True)},
    methods=["GET"],
)
@extend_schema(
    request=CreateShoppingListSerializer,
    responses={
        201: IdResponseSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
    methods=["POST"],
)
class ShoppingListListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        rows = shopping_uc.list_shopping_lists(_shopping_repo(), household_id=hid)
        return Response([_list_summary_row(r) for r in rows])

    def post(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = CreateShoppingListSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                lid = shopping_uc.create_shopping_list(
                    _shopping_repo(),
                    household_id=hid,
                    name=ser.validated_data.get("name", ""),
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response({"id": str(lid)}, status=status.HTTP_201_CREATED)


@extend_schema(
    responses={
        200: ShoppingListDetailResponseSerializer,
        404: DomainErrorSerializer,
    },
    methods=["GET"],
)
@extend_schema(
    request=PatchShoppingListSerializer,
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
class ShoppingListDetailPatchDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, shopping_list_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            lid = UUID(str(shopping_list_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        detail = shopping_uc.get_shopping_list(
            _shopping_repo(),
            household_id=hid,
            list_id=lid,
        )
        if not detail:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(_list_detail_payload(detail))

    def patch(self, request, household_id, shopping_list_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            lid = UUID(str(shopping_list_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = PatchShoppingListSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                shopping_uc.patch_shopping_list(
                    _shopping_repo(),
                    household_id=hid,
                    list_id=lid,
                    name=ser.validated_data["name"],
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, household_id, shopping_list_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            lid = UUID(str(shopping_list_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            with transaction.atomic():
                shopping_uc.delete_shopping_list(
                    _shopping_repo(),
                    household_id=hid,
                    list_id=lid,
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    request=AddShoppingListItemSerializer,
    responses={
        204: None,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
)
class ShoppingListItemCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, shopping_list_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            lid = UUID(str(shopping_list_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = AddShoppingListItemSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            with transaction.atomic():
                shopping_uc.add_shopping_list_item(
                    _shopping_repo(),
                    household_id=hid,
                    list_id=lid,
                    name=v["name"],
                    quantity=v.get("quantity"),
                    unit=v.get("unit"),
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    request=UpdateShoppingListItemSerializer,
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
class ShoppingListItemPatchDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, household_id, shopping_list_item_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            iid = UUID(str(shopping_list_item_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = UpdateShoppingListItemSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        raw = ser.initial_data
        if not isinstance(raw, dict):
            return Response(status=status.HTTP_400_BAD_REQUEST)
        v = ser.validated_data
        try:
            with transaction.atomic():
                shopping_uc.update_shopping_list_item(
                    _shopping_repo(),
                    household_id=hid,
                    item_id=iid,
                    name=v.get("name"),
                    name_set="name" in raw,
                    quantity=v.get("quantity") if "quantity" in raw else None,
                    quantity_set="quantity" in raw,
                    unit=v.get("unit") if "unit" in raw else None,
                    unit_set="unit" in raw,
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, household_id, shopping_list_item_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            iid = UUID(str(shopping_list_item_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            with transaction.atomic():
                shopping_uc.remove_shopping_list_item(
                    _shopping_repo(),
                    household_id=hid,
                    item_id=iid,
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    request=ImportScheduleToShoppingListSerializer,
    responses={
        204: None,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
)
class ShoppingListImportScheduleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, shopping_list_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            lid = UUID(str(shopping_list_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = ImportScheduleToShoppingListSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            with transaction.atomic():
                shopping_uc.import_scheduled_meals_to_shopping_list(
                    _shopping_repo(),
                    _schedule_repo(),
                    _repertoire_repo(),
                    household_id=hid,
                    list_id=lid,
                    start_date=v["start_date"],
                    end_date=v["end_date"],
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)
