"""Household menu API: list, create, detail, update, apply to schedule."""

from uuid import UUID

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from meal_planning.application.dto.menu import (
    MenuDayWriteDTO,
    MenuDishWriteEntryDTO,
    MenuMealWriteDTO,
)
from meal_planning.application.use_cases import household as household_uc
from meal_planning.application.use_cases import menu as menu_uc
from meal_planning.domain.exceptions import DomainError
from meal_planning.domain.exceptions import ValidationError as DomainValidationError
from meal_planning.infrastructure.repositories.django_household_repository import (
    DjangoHouseholdRepository,
)
from meal_planning.infrastructure.repositories.django_menu_repository import (
    DjangoMenuRepository,
)
from meal_planning.infrastructure.repositories.django_repertoire_repository import (
    DjangoRepertoireRepository,
)
from meal_planning.infrastructure.repositories.django_schedule_repository import (
    DjangoScheduleRepository,
)
from meal_planning.interfaces.api.domain_errors import domain_error_response
from meal_planning.interfaces.api.openapi_schema import (
    DomainErrorSerializer,
    IdResponseSerializer,
    MenuDetailResponseSerializer,
    MenuSummarySerializer,
)
from meal_planning.interfaces.api.serializers import (
    ApplyMenuSerializer,
    CreateMenuSerializer,
    UpdateMenuSerializer,
)


def _household_repo() -> DjangoHouseholdRepository:
    return DjangoHouseholdRepository()


def _menu_repo() -> DjangoMenuRepository:
    return DjangoMenuRepository()


def _repertoire_repo() -> DjangoRepertoireRepository:
    return DjangoRepertoireRepository()


def _schedule_repo() -> DjangoScheduleRepository:
    return DjangoScheduleRepository()


def _membership_or_404(request, household_id: UUID):
    return household_uc.get_membership(
        _household_repo(),
        user_id=request.user.pk,
        household_id=household_id,
    )


def _validated_days_to_dtos(days: list) -> tuple[MenuDayWriteDTO, ...]:
    return tuple(
        MenuDayWriteDTO(
            meals=tuple(
                MenuMealWriteDTO(
                    mealtime=m["mealtime"],
                    dishes=tuple(
                        MenuDishWriteEntryDTO(
                            dish_id=e["dish_id"],
                            leftovers=e["leftovers"],
                        )
                        for e in m["dishes_resolved"]
                    ),
                )
                for m in day["meals"]
            ),
        )
        for day in days
    )


def _menu_detail_payload(detail):
    return {
        "id": str(detail.id),
        "name": detail.name,
        "days": [
            {
                "id": str(d.id),
                "position": d.position,
                "meals": [
                    {
                        "id": str(m.id),
                        "mealtime": m.mealtime,
                        "dishes": [
                            {
                                "id": str(x.id),
                                "name": x.name,
                                "leftovers": x.leftovers,
                            }
                            for x in m.dishes
                        ],
                    }
                    for m in d.meals
                ],
            }
            for d in detail.days
        ],
    }


@extend_schema(
    responses={200: MenuSummarySerializer(many=True)},
    methods=["GET"],
)
@extend_schema(
    request=CreateMenuSerializer,
    responses={
        201: IdResponseSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
    methods=["POST"],
)
class MenuListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        rows = menu_uc.list_menus(_menu_repo(), household_id=hid)
        return Response(
            [
                {
                    "id": str(r.id),
                    "name": r.name,
                    "day_count": r.day_count,
                }
                for r in rows
            ],
        )

    def post(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = CreateMenuSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        days_dto = _validated_days_to_dtos(v["days"])
        try:
            with transaction.atomic():
                mid = menu_uc.create_menu(
                    _menu_repo(),
                    _repertoire_repo(),
                    household_id=hid,
                    name=v["name"],
                    days=days_dto,
                )
        except DomainValidationError as e:
            return domain_error_response(e)
        except DomainError as e:
            return domain_error_response(e)
        return Response({"id": str(mid)}, status=status.HTTP_201_CREATED)


@extend_schema(
    responses={
        200: MenuDetailResponseSerializer,
        404: DomainErrorSerializer,
    },
    methods=["GET"],
)
@extend_schema(
    request=UpdateMenuSerializer,
    responses={
        200: MenuDetailResponseSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
    methods=["PATCH"],
)
class MenuDetailUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, menu_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            mid = UUID(str(menu_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            detail = menu_uc.get_menu_detail(
                _menu_repo(),
                household_id=hid,
                menu_id=mid,
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(_menu_detail_payload(detail))

    def patch(self, request, household_id, menu_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            mid = UUID(str(menu_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = UpdateMenuSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        raw = ser.initial_data
        name = v.get("name") if isinstance(raw, dict) and "name" in raw else None
        days_dto = (
            _validated_days_to_dtos(v["days"])
            if isinstance(raw, dict) and "days" in raw
            else None
        )
        try:
            with transaction.atomic():
                menu_uc.update_menu(
                    _menu_repo(),
                    _repertoire_repo(),
                    household_id=hid,
                    menu_id=mid,
                    name=name,
                    days=days_dto,
                )
        except DomainValidationError as e:
            return domain_error_response(e)
        except DomainError as e:
            return domain_error_response(e)
        try:
            detail = menu_uc.get_menu_detail(
                _menu_repo(),
                household_id=hid,
                menu_id=mid,
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(_menu_detail_payload(detail))


@extend_schema(
    request=ApplyMenuSerializer,
    responses={
        204: None,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
        409: DomainErrorSerializer,
    },
)
class MenuApplyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, menu_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            mid = UUID(str(menu_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = ApplyMenuSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            with transaction.atomic():
                menu_uc.apply_menu_to_schedule(
                    _menu_repo(),
                    _schedule_repo(),
                    _repertoire_repo(),
                    household_id=hid,
                    menu_id=mid,
                    start_date=v["start_date"],
                    overwrite_existing=v["overwrite_existing"],
                )
        except DomainValidationError as e:
            return domain_error_response(e)
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)
