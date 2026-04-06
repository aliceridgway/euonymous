"""Django admin registrations for meal_planning ORM."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from meal_planning.infrastructure.orm.models import (
    Dish,
    Household,
    Ingredient,
    Invitation,
    Member,
    Menu,
    MenuDay,
    MenuMeal,
    MenuMealDish,
    Recipe,
    RecipeItem,
    ScheduledDay,
    ScheduledMeal,
    ScheduledMealDish,
    ShoppingList,
    ShoppingListItem,
    User,
)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active")
    search_fields = ("email", "first_name", "last_name")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
        ("Households", {"fields": ("primary_household",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )


@admin.register(Household)
class HouseholdAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("user", "household", "role", "created_at")
    list_filter = ("role",)
    search_fields = ("user__email", "household__name")


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ("email", "household", "expires_at", "accepted_at", "created_at")
    search_fields = ("email", "token")
    readonly_fields = ("token", "created_at")


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "household")
    search_fields = ("name",)
    list_filter = ("household",)


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ("name", "household", "deleted_at")
    search_fields = ("name",)
    list_filter = ("household", "deleted_at")
    raw_id_fields = ("household",)

    def get_queryset(self, request):
        return Dish.all_objects.select_related("household")


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("dish", "url")
    search_fields = ("method", "url")
    raw_id_fields = ("dish",)


@admin.register(RecipeItem)
class RecipeItemAdmin(admin.ModelAdmin):
    list_display = ("recipe", "ingredient", "quantity", "unit", "position")
    list_filter = ("recipe__dish__household",)
    raw_id_fields = ("recipe", "ingredient")


@admin.register(ScheduledDay)
class ScheduledDayAdmin(admin.ModelAdmin):
    list_display = ("date", "household")
    list_filter = ("household",)
    raw_id_fields = ("household",)


@admin.register(ScheduledMeal)
class ScheduledMealAdmin(admin.ModelAdmin):
    list_display = ("mealtime", "day")
    search_fields = ("mealtime",)
    raw_id_fields = ("day",)


@admin.register(ScheduledMealDish)
class ScheduledMealDishAdmin(admin.ModelAdmin):
    list_display = ("meal", "dish", "position", "leftovers")
    raw_id_fields = ("meal", "dish")


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ("name", "household")
    search_fields = ("name",)
    raw_id_fields = ("household",)


@admin.register(MenuDay)
class MenuDayAdmin(admin.ModelAdmin):
    list_display = ("menu", "position")
    raw_id_fields = ("menu",)


@admin.register(MenuMeal)
class MenuMealAdmin(admin.ModelAdmin):
    list_display = ("mealtime", "menu_day")
    raw_id_fields = ("menu_day",)


@admin.register(MenuMealDish)
class MenuMealDishAdmin(admin.ModelAdmin):
    list_display = ("meal", "dish", "position", "leftovers")
    raw_id_fields = ("meal", "dish")


@admin.register(ShoppingList)
class ShoppingListAdmin(admin.ModelAdmin):
    list_display = ("name", "household", "updated_at")
    search_fields = ("name",)
    raw_id_fields = ("household",)


@admin.register(ShoppingListItem)
class ShoppingListItemAdmin(admin.ModelAdmin):
    list_display = ("name", "quantity", "unit", "shopping_list")
    search_fields = ("name",)
    raw_id_fields = ("shopping_list",)
