"""Household, membership, and invitation API views."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from meal_planning.application.use_cases import household as household_uc
from meal_planning.domain.exceptions import DomainError
from meal_planning.domain.exceptions import ValidationError as DomainValidationError
from meal_planning.infrastructure.orm.models import Member
from meal_planning.infrastructure.repositories.django_household_repository import (
    DjangoHouseholdRepository,
)
from meal_planning.interfaces.api.domain_errors import domain_error_response
from meal_planning.interfaces.api.openapi_schema import (
    AcceptInvitationResponseSerializer,
    DomainErrorSerializer,
    HouseholdDetailResponseSerializer,
    HouseholdRowSerializer,
    IdResponseSerializer,
    InvitationCreatedSerializer,
    LeaveHouseholdResponseSerializer,
)
from meal_planning.interfaces.api.serializers import (
    AcceptInvitationSerializer,
    CreateHouseholdSerializer,
    InviteMemberSerializer,
    LeaveHouseholdSerializer,
)


def _repo() -> DjangoHouseholdRepository:
    return DjangoHouseholdRepository()


@extend_schema(
    responses={200: HouseholdRowSerializer(many=True)},
    methods=["GET"],
)
@extend_schema(
    request=CreateHouseholdSerializer,
    responses={201: IdResponseSerializer},
    methods=["POST"],
)
class HouseholdListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        rows = household_uc.list_memberships(_repo(), user_id=request.user.pk)
        return Response(
            [
                {
                    "id": str(m.household_id),
                    "name": m.household_name,
                    "role": m.role,
                    "member_id": str(m.member_id),
                }
                for m in rows
            ],
        )

    def post(self, request, *args, **kwargs):
        ser = CreateHouseholdSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            hid = household_uc.create_household(
                _repo(),
                user_id=request.user.pk,
                name=ser.validated_data["name"],
            )
        except DomainValidationError as e:
            return domain_error_response(e)
        return Response({"id": str(hid)}, status=status.HTTP_201_CREATED)


@extend_schema(responses={200: HouseholdDetailResponseSerializer})
class HouseholdDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        m = household_uc.get_membership(
            _repo(), user_id=request.user.pk, household_id=hid
        )
        if not m:
            return Response(status=status.HTTP_404_NOT_FOUND)
        others = Member.objects.filter(household_id=hid).exclude(
            user_id=request.user.pk,
        )
        other_members = [
            {"member_id": str(om.id), "email": om.user.email} for om in others
        ]
        return Response(
            {
                "id": str(m.household_id),
                "name": m.household_name,
                "role": m.role,
                "member_id": str(m.member_id),
                "other_members": other_members,
            },
        )


@extend_schema(
    request=InviteMemberSerializer,
    responses={
        201: InvitationCreatedSerializer,
        404: DomainErrorSerializer,
        409: DomainErrorSerializer,
    },
)
class HouseholdInviteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = InviteMemberSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            _, inv_id = household_uc.invite_member(
                _repo(),
                inviter_user_id=request.user.pk,
                household_id=hid,
                email=ser.validated_data["email"],
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(
            {"invitation_id": str(inv_id)},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    request=LeaveHouseholdSerializer,
    responses={
        200: LeaveHouseholdResponseSerializer,
        400: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
)
class HouseholdLeaveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, household_id, *args, **kwargs):
        try:
            hid = UUID(str(household_id))
        except ValueError:
            return Response(status=status.HTTP_404_NOT_FOUND)
        ser = LeaveHouseholdSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        successor = ser.validated_data.get("successor_member_id")
        try:
            result = household_uc.leave_household(
                _repo(),
                user_id=request.user.pk,
                household_id=hid,
                successor_member_id=successor,
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(
            {
                "left": result.left,
                "primary_household_selection_required": (
                    result.primary_household_selection_required
                ),
                "remaining_household_ids": [
                    str(x) for x in result.remaining_household_ids
                ],
            },
        )


@extend_schema(
    request=AcceptInvitationSerializer,
    responses={
        200: AcceptInvitationResponseSerializer,
        400: DomainErrorSerializer,
        403: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
)
class AcceptInvitationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        ser = AcceptInvitationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            hid, created = household_uc.accept_invitation(
                _repo(),
                user_id=request.user.pk,
                user_email=request.user.email,
                token=ser.validated_data["token"],
            )
        except DomainError as e:
            return domain_error_response(e)
        return Response(
            {
                "household_id": str(hid),
                "membership_created": created,
            },
        )
