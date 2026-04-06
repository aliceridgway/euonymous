"""Household schedule API: range read, add meal, remove dish from meal."""

from uuid import UUID

from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from meal_planning.application.use_cases import household as household_uc
from meal_planning.application.use_cases import schedule as schedule_uc
from meal_planning.domain.exceptions import DomainError
from meal_planning.domain.exceptions import ValidationError as DomainValidationError
from meal_planning.infrastructure.repositories.django_household_repository import (
    DjangoHouseholdRepository,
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
    ScheduleRangeResponseSerializer,
)
from meal_planning.interfaces.api.serializers import (
    ScheduleDateRangeQuerySerializer,
    ScheduledMealDishLeftoversPatchSerializer,
    ScheduleMealWriteSerializer,
)


def _household_repo() -> DjangoHouseholdRepository:
    return DjangoHouseholdRepository()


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


def _schedule_days_payload(rows):
    return [
        {
            "date": d.date.isoformat(),
            "meals": [
                {
                    "id": str(m.id),
                    "mealtime": m.mealtime,
                    "dishes": [
                        {
                            "id": str(x.id),
                            "name": x.name,
                            "scheduled_meal_dish_id": str(x.scheduled_meal_dish_id),
                            "leftovers": x.leftovers,
                        }
                        for x in m.dishes
                    ],
                }
                for m in d.meals
            ],
        }
        for d in rows
    ]


@extend_schema(
    parameters=[
        OpenApiParameter(
            "start_date",
            OpenApiTypes.DATE,
            OpenApiParameter.QUERY,
            required=True,
        ),
        OpenApiParameter(
            "end_date",
            OpenApiTypes.DATE,
            OpenApiParameter.QUERY,
            required=True,
        ),
    ],
    responses={
        200: ScheduleRangeResponseSerializer,
        400: DomainErrorSerializer,
    },
)
class ScheduleRangeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = ScheduleDateRangeQuerySerializer(data=request.query_params)
        ser.is_valid(raise_exception=True)
        try:
            rows = schedule_uc.list_schedule(
                _schedule_repo(),
                household_id=hid,
                start_date=ser.validated_data["start_date"],
                end_date=ser.validated_data["end_date"],
            )
        except DomainValidationError as e:
            return domain_error_response(e)
        return Response({"days": _schedule_days_payload(rows)})


@extend_schema(
    request=ScheduleMealWriteSerializer,
    responses={
        204: None,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
        409: DomainErrorSerializer,
    },
)
class ScheduleMealCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = ScheduleMealWriteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            with transaction.atomic():
                schedule_uc.schedule_meal(
                    _repertoire_repo(),
                    _schedule_repo(),
                    household_id=hid,
                    day_date=v["date"],
                    mealtime=v["mealtime"],
                    dish_name=v["dish_name"],
                    leftovers=v["leftovers"],
                )
        except DomainValidationError as e:
            return domain_error_response(e)
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    request=ScheduledMealDishLeftoversPatchSerializer,
    responses={
        204: None,
        404: DomainErrorSerializer,
    },
)
class ScheduledMealDishLeftoversPatchView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, household_id, scheduled_meal_dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            link_id = UUID(str(scheduled_meal_dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = ScheduledMealDishLeftoversPatchSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                schedule_uc.patch_scheduled_meal_dish_leftovers(
                    _schedule_repo(),
                    household_id=hid,
                    scheduled_meal_dish_id=link_id,
                    leftovers=ser.validated_data["leftovers"],
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    responses={
        204: None,
        404: DomainErrorSerializer,
    },
)
class ScheduledMealDishRemoveView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, household_id, meal_id, dish_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
            mid = UUID(str(meal_id))
            did = UUID(str(dish_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not _membership_or_404(request, hid):
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            with transaction.atomic():
                schedule_uc.remove_dish_from_scheduled_meal(
                    _schedule_repo(),
                    household_id=hid,
                    meal_id=mid,
                    dish_id=did,
                )
        except DomainError as e:
            return domain_error_response(e)
        return Response(status=status.HTTP_204_NO_CONTENT)
