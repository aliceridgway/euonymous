"""API v1 URL routes."""

from django.urls import path

from meal_planning.interfaces.api.dish_views import (
    DishDetailUpdateView,
    DishListCreateView,
    DishRemoveView,
    RecipeItemCreateView,
    RecipeItemUpdateDestroyView,
    RecipePatchView,
)
from meal_planning.interfaces.api.household_views import (
    AcceptInvitationView,
    HouseholdDetailView,
    HouseholdInviteView,
    HouseholdLeaveView,
    HouseholdListCreateView,
)
from meal_planning.interfaces.api.menu_views import (
    MenuApplyView,
    MenuDetailUpdateView,
    MenuListCreateView,
)
from meal_planning.interfaces.api.schedule_views import (
    ScheduledMealDishLeftoversPatchView,
    ScheduledMealDishRemoveView,
    ScheduleMealCreateView,
    ScheduleRangeView,
)
from meal_planning.interfaces.api.shopping_views import (
    ShoppingListDetailPatchDeleteView,
    ShoppingListImportScheduleView,
    ShoppingListItemCreateView,
    ShoppingListItemPatchDeleteView,
    ShoppingListListCreateView,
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
    path(
        "households/<uuid:household_id>/recipe-items/<uuid:recipe_item_id>/",
        RecipeItemUpdateDestroyView.as_view(),
        name="recipe-item-update-destroy",
    ),
    path(
        "households/<uuid:household_id>/dishes/<uuid:dish_id>/recipe-items/",
        RecipeItemCreateView.as_view(),
        name="dish-recipe-item-create",
    ),
    path(
        "households/<uuid:household_id>/dishes/<uuid:dish_id>/recipe/",
        RecipePatchView.as_view(),
        name="dish-recipe-patch",
    ),
    path(
        "households/<uuid:household_id>/dishes/<uuid:dish_id>/remove/",
        DishRemoveView.as_view(),
        name="dish-remove",
    ),
    path(
        "households/<uuid:household_id>/dishes/<uuid:dish_id>/",
        DishDetailUpdateView.as_view(),
        name="dish-detail-update",
    ),
    path(
        "households/<uuid:household_id>/dishes/",
        DishListCreateView.as_view(),
        name="dish-list-create",
    ),
    path(
        "households/<uuid:household_id>/schedule/meal-dishes/<uuid:scheduled_meal_dish_id>/",
        ScheduledMealDishLeftoversPatchView.as_view(),
        name="schedule-meal-dish-leftovers-patch",
    ),
    path(
        "households/<uuid:household_id>/schedule/meals/<uuid:meal_id>/dishes/<uuid:dish_id>/",
        ScheduledMealDishRemoveView.as_view(),
        name="schedule-meal-dish-remove",
    ),
    path(
        "households/<uuid:household_id>/schedule/meals/",
        ScheduleMealCreateView.as_view(),
        name="schedule-meal-create",
    ),
    path(
        "households/<uuid:household_id>/schedule/",
        ScheduleRangeView.as_view(),
        name="schedule-range",
    ),
    path(
        "households/<uuid:household_id>/menus/<uuid:menu_id>/apply/",
        MenuApplyView.as_view(),
        name="menu-apply",
    ),
    path(
        "households/<uuid:household_id>/menus/<uuid:menu_id>/",
        MenuDetailUpdateView.as_view(),
        name="menu-detail-update",
    ),
    path(
        "households/<uuid:household_id>/menus/",
        MenuListCreateView.as_view(),
        name="menu-list-create",
    ),
    path(
        "households/<uuid:household_id>/shopping-list-items/<uuid:shopping_list_item_id>/",
        ShoppingListItemPatchDeleteView.as_view(),
        name="shopping-list-item-patch-delete",
    ),
    path(
        "households/<uuid:household_id>/shopping-lists/<uuid:shopping_list_id>/import-schedule/",
        ShoppingListImportScheduleView.as_view(),
        name="shopping-list-import-schedule",
    ),
    path(
        "households/<uuid:household_id>/shopping-lists/<uuid:shopping_list_id>/items/",
        ShoppingListItemCreateView.as_view(),
        name="shopping-list-item-create",
    ),
    path(
        "households/<uuid:household_id>/shopping-lists/<uuid:shopping_list_id>/",
        ShoppingListDetailPatchDeleteView.as_view(),
        name="shopping-list-detail-patch-delete",
    ),
    path(
        "households/<uuid:household_id>/shopping-lists/",
        ShoppingListListCreateView.as_view(),
        name="shopping-list-list-create",
    ),
]
