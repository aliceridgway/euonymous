"""Auth and current-user API views (JWT access in body, refresh in httpOnly cookie)."""

from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from meal_planning.interfaces.api.cookies import (
    clear_refresh_cookie,
    set_refresh_cookie,
)
from meal_planning.interfaces.api.serializers import RegisterSerializer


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


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        return Response(
            {
                "id": user.pk,
                "email": user.email,
            }
        )
