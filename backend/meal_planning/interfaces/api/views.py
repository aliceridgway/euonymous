"""Auth and current-user API views (JWT access in body, refresh in httpOnly cookie)."""

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from meal_planning.application.use_cases import household as household_uc
from meal_planning.domain.exceptions import DomainError
from meal_planning.infrastructure.repositories.django_household_repository import (
    DjangoHouseholdRepository,
)
from meal_planning.interfaces.api.cookies import (
    clear_refresh_cookie,
    set_refresh_cookie,
)
from meal_planning.interfaces.api.domain_errors import domain_error_response
from meal_planning.interfaces.api.openapi_schema import (
    AccessTokenResponseSerializer,
    DomainErrorSerializer,
    MeResponseSerializer,
)
from meal_planning.interfaces.api.serializers import (
    MePatchSerializer,
    RegisterSerializer,
)


class RefreshCookieRequestSerializer(serializers.Serializer):
    """Browser clients send `{}`; refresh is read from the httpOnly cookie."""


@extend_schema(
    request=TokenObtainPairSerializer,
    responses={200: AccessTokenResponseSerializer},
    auth=[],
    description=(
        "Return access in JSON; set rotating refresh token in httpOnly cookie only."
    ),
)
class CookieTokenObtainPairView(TokenObtainPairView):
    """Return access in JSON; set rotating refresh token in httpOnly cookie only."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code != status.HTTP_200_OK:
            return response
        refresh = response.data.get("refresh")
        access = response.data.get("access")
        if refresh:
            set_refresh_cookie(response, refresh)
        response.data = {"access": access}
        return response


@extend_schema(
    request=RefreshCookieRequestSerializer,
    responses={200: AccessTokenResponseSerializer},
    auth=[],
    description=(
        "Read refresh from cookie; return access; rotate refresh cookie when enabled."
    ),
)
class CookieTokenRefreshView(TokenRefreshView):
    """Read refresh from cookie; return access; rotate refresh cookie when enabled."""

    def post(self, request, *args, **kwargs):
        raw = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not raw:
            raise InvalidToken("No refresh token cookie.")

        serializer = self.get_serializer(data={"refresh": raw})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0]) from e

        data = serializer.validated_data
        out = Response({"access": data["access"]}, status=status.HTTP_200_OK)
        new_refresh = data.get("refresh")
        if new_refresh:
            set_refresh_cookie(out, new_refresh)
        return out


@extend_schema(
    request=RegisterSerializer,
    responses={201: AccessTokenResponseSerializer},
    auth=[],
)
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        refresh = RefreshToken.for_user(user)
        response = Response(
            {"access": str(refresh.access_token)},
            status=status.HTTP_201_CREATED,
        )
        set_refresh_cookie(response, str(refresh))
        return response


@extend_schema(
    request=None,
    responses={204: None},
    auth=[],
)
class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = Response(status=status.HTTP_204_NO_CONTENT)
        raw = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if raw:
            try:
                token = RefreshToken(raw)
                token.blacklist()
            except (TokenError, AttributeError):
                pass
        clear_refresh_cookie(response)
        return response


@extend_schema(
    responses={200: MeResponseSerializer},
    methods=["GET"],
)
@extend_schema(
    request=MePatchSerializer,
    responses={
        200: MeResponseSerializer,
        400: DomainErrorSerializer,
        403: DomainErrorSerializer,
        404: DomainErrorSerializer,
    },
    methods=["PATCH"],
)
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        memberships = household_uc.list_memberships(
            DjangoHouseholdRepository(),
            user_id=user.pk,
        )
        return Response(
            {
                "id": user.pk,
                "email": user.email,
                "primary_household_id": (
                    str(user.primary_household_id)
                    if user.primary_household_id
                    else None
                ),
                "memberships": [
                    {
                        "household_id": str(m.household_id),
                        "household_name": m.household_name,
                        "role": m.role,
                        "member_id": str(m.member_id),
                    }
                    for m in memberships
                ],
            },
        )

    def patch(self, request, *args, **kwargs):
        ser = MePatchSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            household_uc.set_primary_household(
                DjangoHouseholdRepository(),
                user_id=request.user.pk,
                household_id=ser.validated_data["primary_household_id"],
            )
        except DomainError as e:
            return domain_error_response(e)
        request.user.refresh_from_db(fields=["primary_household_id"])
        return self.get(request, *args, **kwargs)
