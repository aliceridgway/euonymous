"""Django ORM models for meal_planning."""

import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    """Manager for email-based users (no username)."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class Household(models.Model):
    """A meal-planning household; soft-deactivated when the sole member leaves."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class MemberRole(models.TextChoices):
    OWNER = "owner", "Owner"
    MEMBER = "member", "Member"


class Member(models.Model):
    """User↔household membership; one owner per active household."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "User",
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="members",
    )
    role = models.CharField(
        max_length=20,
        choices=MemberRole.choices,
        default=MemberRole.MEMBER,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "household"],
                name="unique_member_per_household",
            ),
        ]
        ordering = ["household", "role"]

    def __str__(self) -> str:
        return f"{self.user.email} @ {self.household.name} ({self.role})"


class Invitation(models.Model):
    """Pending invitation to join a household as member."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    email = models.EmailField()
    token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["household", "email"],
                condition=models.Q(accepted_at__isnull=True),
                name="unique_pending_invite_per_household_email",
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Invite {self.email} → {self.household.name}"


class User(AbstractUser):
    """Application user; email is the unique login identifier."""

    username = None
    email = models.EmailField("email address", unique=True)
    primary_household = models.ForeignKey(
        Household,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="primary_for_users",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    def __str__(self) -> str:
        return self.email


class DishQuerySet(models.QuerySet):
    def active(self):
        return self.filter(deleted_at__isnull=True)


class DishManager(models.Manager.from_queryset(DishQuerySet)):
    """Default queryset excludes soft-deleted dishes."""

    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class Ingredient(models.Model):
    """Ingredient name unique per household (case-insensitive)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="ingredients",
    )
    name = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "household",
                name="unique_ingredient_name_ci_per_household",
            ),
        ]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.household_id})"


class Dish(models.Model):
    """A repertoire dish; soft-deleted while hiding from default queries."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="dishes",
    )
    name = models.CharField(max_length=200)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = DishManager()
    all_objects = models.Manager()  # noqa: DJ012 — unfiltered; default manager must stay first

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "household",
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_dish_name_ci_per_household",
            ),
        ]
        ordering = ["name"]
        indexes = [
            models.Index(fields=["household", "deleted_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.household_id})"


class Recipe(models.Model):
    """1:1 recipe shell for a dish (method, URL, lines)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dish = models.OneToOneField(
        Dish,
        on_delete=models.CASCADE,
        related_name="recipe",
    )
    method = models.TextField(blank=True, default="")
    url = models.URLField(blank=True, default="")

    class Meta:
        ordering = ["dish_id"]

    def __str__(self) -> str:
        return f"Recipe for {self.dish_id}"


class ScheduledDay(models.Model):
    """Calendar day with meals; row exists only while at least one meal remains."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="scheduled_days",
    )
    date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["household", "date"],
                name="unique_scheduled_day_per_household_date",
            ),
        ]
        ordering = ["household", "date"]
        indexes = [
            models.Index(fields=["household", "date"]),
        ]

    def __str__(self) -> str:
        return f"{self.date} @ {self.household_id}"


class ScheduledMeal(models.Model):
    """Meals on a scheduled day, one per mealtime (case-insensitive uniqueness)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    day = models.ForeignKey(
        ScheduledDay,
        on_delete=models.CASCADE,
        related_name="meals",
    )
    mealtime = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("mealtime"),
                "day",
                name="unique_mealtime_ci_per_scheduled_day",
            ),
        ]
        ordering = ["day", "mealtime"]

    def __str__(self) -> str:
        return f"{self.mealtime} on {self.day_id}"


class ScheduledMealDish(models.Model):
    """Dish reference on a scheduled meal; same dish at most once per meal."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meal = models.ForeignKey(
        ScheduledMeal,
        on_delete=models.CASCADE,
        related_name="meal_dishes",
    )
    dish = models.ForeignKey(
        Dish,
        on_delete=models.CASCADE,
        related_name="scheduled_meal_links",
    )
    position = models.PositiveIntegerField(default=0)
    leftovers = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["meal", "dish"],
                name="unique_dish_per_scheduled_meal",
            ),
        ]
        ordering = ["meal", "position", "id"]

    def __str__(self) -> str:
        return f"{self.dish_id} @ meal {self.meal_id}"


class Menu(models.Model):
    """Household menu blueprint (ordered days, not calendar-bound)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="menus",
    )
    name = models.CharField(max_length=200)

    class Meta:
        ordering = ["household", "name"]
        indexes = [
            models.Index(fields=["household", "name"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.household_id})"


class MenuDay(models.Model):
    """One step in a menu sequence (day 1..N)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE,
        related_name="menu_days",
    )
    position = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["menu", "position"],
                name="unique_menu_day_position_per_menu",
            ),
        ]
        ordering = ["menu", "position"]
        indexes = [
            models.Index(fields=["menu", "position"]),
        ]

    def __str__(self) -> str:
        return f"day {self.position} @ menu {self.menu_id}"


class MenuMeal(models.Model):
    """Meal slot on a menu day; one row per mealtime (case-insensitive)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    menu_day = models.ForeignKey(
        MenuDay,
        on_delete=models.CASCADE,
        related_name="meals",
    )
    mealtime = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("mealtime"),
                "menu_day",
                name="unique_mealtime_ci_per_menu_day",
            ),
        ]
        ordering = ["menu_day", "mealtime"]

    def __str__(self) -> str:
        return f"{self.mealtime} on menu day {self.menu_day_id}"


class MenuMealDish(models.Model):
    """Dish on a menu meal; same dish at most once per meal."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meal = models.ForeignKey(
        MenuMeal,
        on_delete=models.CASCADE,
        related_name="meal_dishes",
    )
    dish = models.ForeignKey(
        Dish,
        on_delete=models.CASCADE,
        related_name="menu_meal_links",
    )
    position = models.PositiveIntegerField(default=0)
    leftovers = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["meal", "dish"],
                name="unique_dish_per_menu_meal",
            ),
        ]
        ordering = ["meal", "position", "id"]

    def __str__(self) -> str:
        return f"{self.dish_id} @ menu meal {self.meal_id}"


class RecipeItem(models.Model):
    """One line on a recipe: one ingredient, optional quantity and unit."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="items",
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="recipe_items",
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
    )
    unit = models.CharField(max_length=64, blank=True, null=True)  # noqa: DJ001
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["recipe", "position", "id"]
        indexes = [
            models.Index(fields=["recipe", "position"]),
        ]

    def __str__(self) -> str:
        return f"{self.ingredient.name} @ {self.recipe_id}"


class ShoppingList(models.Model):
    """Household shopping list container."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(
        Household,
        on_delete=models.CASCADE,
        related_name="shopping_lists",
    )
    name = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["household", "-updated_at"]
        indexes = [
            models.Index(fields=["household"]),
        ]

    def __str__(self) -> str:
        return self.name or f"List {self.pk}"


class ShoppingListItem(models.Model):
    """Line on a shopping list; quantity is always positive at rest."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shopping_list = models.ForeignKey(
        ShoppingList,
        on_delete=models.CASCADE,
        related_name="items",
    )
    name = models.CharField(max_length=200)
    quantity = models.DecimalField(max_digits=12, decimal_places=4)
    unit = models.CharField(max_length=64, blank=True, null=True)  # noqa: DJ001

    class Meta:
        ordering = ["shopping_list", "id"]
        indexes = [
            models.Index(fields=["shopping_list"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.shopping_list_id})"
