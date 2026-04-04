import pytest
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient

from tests.factories.user import UserFactory

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
class TestRegister:
    def test_register_creates_user_and_returns_access_cookie(self, api_client):
        res = api_client.post(
            "/api/v1/auth/register/",
            {
                "email": "new@example.com",
                "password": "strong-pass-1",
                "password_confirm": "strong-pass-1",
            },
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        assert "access" in res.data
        assert "refresh" not in res.data
        assert User.objects.filter(email="new@example.com").exists()
        cookie = res.cookies.get("refresh_token")
        assert cookie is not None
        assert cookie["httponly"] is True

    def test_register_duplicate_email(self, api_client):
        UserFactory(email="dup@example.com")
        res = api_client.post(
            "/api/v1/auth/register/",
            {
                "email": "dup@example.com",
                "password": "strong-pass-1",
                "password_confirm": "strong-pass-1",
            },
            format="json",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestLogin:
    def test_login_sets_refresh_cookie_and_access_json(self, api_client):
        UserFactory(email="login@example.com", password="secret12345")
        res = api_client.post(
            "/api/v1/auth/login/",
            {"email": "login@example.com", "password": "secret12345"},
            format="json",
        )
        assert res.status_code == status.HTTP_200_OK
        assert "access" in res.data
        assert "refresh" not in res.data
        cookie = res.cookies.get("refresh_token")
        assert cookie is not None
        assert cookie["httponly"] is True

    def test_login_invalid_credentials(self, api_client):
        res = api_client.post(
            "/api/v1/auth/login/",
            {"email": "nope@example.com", "password": "wrong"},
            format="json",
        )
        assert res.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRefresh:
    def test_refresh_with_cookie_returns_new_access(self, api_client):
        UserFactory(email="ref@example.com", password="pw12345678")
        login = api_client.post(
            "/api/v1/auth/login/",
            {"email": "ref@example.com", "password": "pw12345678"},
            format="json",
        )
        assert login.status_code == status.HTTP_200_OK
        refresh_cookie = login.cookies["refresh_token"]
        api_client.cookies.load({"refresh_token": refresh_cookie.value})
        res = api_client.post("/api/v1/auth/refresh/", {}, format="json")
        assert res.status_code == status.HTTP_200_OK
        assert "access" in res.data
        assert "refresh" not in res.data

    def test_refresh_missing_cookie_401(self, api_client):
        res = api_client.post("/api/v1/auth/refresh/", {}, format="json")
        assert res.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMe:
    def test_me_without_token_401(self, api_client):
        res = api_client.get("/api/v1/me/")
        assert res.status_code == status.HTTP_401_UNAUTHORIZED

    def test_me_with_bearer_200(self, api_client):
        user = UserFactory(email="me@example.com")
        login = api_client.post(
            "/api/v1/auth/login/",
            {"email": user.email, "password": "testpass123"},
            format="json",
        )
        token = login.data["access"]
        res = api_client.get("/api/v1/me/", HTTP_AUTHORIZATION=f"Bearer {token}")
        assert res.status_code == status.HTTP_200_OK
        assert res.data["email"] == user.email
        assert res.data["id"] == user.pk
        assert "primary_household_id" in res.data
        assert "memberships" in res.data
        assert res.data["primary_household_id"] is None
        assert res.data["memberships"] == []


@pytest.mark.django_db
class TestLogout:
    def test_logout_clears_cookie(self, api_client):
        UserFactory(email="out@example.com", password="pw12345678")
        login = api_client.post(
            "/api/v1/auth/login/",
            {"email": "out@example.com", "password": "pw12345678"},
            format="json",
        )
        api_client.cookies.load({"refresh_token": login.cookies["refresh_token"].value})
        res = api_client.post("/api/v1/auth/logout/", {}, format="json")
        assert res.status_code == status.HTTP_204_NO_CONTENT
        cleared = res.cookies.get("refresh_token")
        assert cleared is not None
        assert cleared.value == ""
