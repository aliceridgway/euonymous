"""API v1 URL routes."""

from django.urls import path

from meal_planning.interfaces.api.household_views import (
    AcceptInvitationView,
    HouseholdDetailView,
    HouseholdInviteView,
    HouseholdLeaveView,
    HouseholdListCreateView,
)
from meal_planning.interfaces.api.views import (
    CookieTokenObtainPairView,
    CookieTokenRefreshView,
    LogoutView,
    MeView,
    RegisterView,
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", CookieTokenObtainPairView.as_view(), name="auth-login"),
    path("auth/refresh/", CookieTokenRefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="me"),
    path(
        "households/",
        HouseholdListCreateView.as_view(),
        name="household-list-create",
    ),
    path(
        "households/<uuid:household_id>/",
        HouseholdDetailView.as_view(),
        name="household-detail",
    ),
    path(
        "households/<uuid:household_id>/invitations/",
        HouseholdInviteView.as_view(),
        name="household-invite",
    ),
    path(
        "households/<uuid:household_id>/leave/",
        HouseholdLeaveView.as_view(),
        name="household-leave",
    ),
    path(
        "invitations/accept/",
        AcceptInvitationView.as_view(),
        name="invitations-accept",
    ),
]
