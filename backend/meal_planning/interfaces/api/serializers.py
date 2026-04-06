"""DRF serializers for auth input validation (shape and password rules only)."""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("email", "password", "password_confirm")

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        validate_password(attrs["password"])
        return attrs

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return User.objects.normalize_email(value)

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class CreateHouseholdSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)


class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()


class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=256)


class LeaveHouseholdSerializer(serializers.Serializer):
    successor_member_id = serializers.UUIDField(required=False, allow_null=True)


class MePatchSerializer(serializers.Serializer):
    primary_household_id = serializers.UUIDField()


class CreateDishSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)


class UpdateDishSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)


class RecipePatchSerializer(serializers.Serializer):
    method = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=100_000,
    )
    url = serializers.URLField(required=False, allow_null=True, allow_blank=True)

    def validate(self, attrs):
        data = self.initial_data
        if not isinstance(data, dict):
            raise serializers.ValidationError("Invalid payload.")
        if not any(k in data for k in ("method", "url")):
            raise serializers.ValidationError("Provide at least one of: method, url.")
        return attrs


class AddRecipeItemSerializer(serializers.Serializer):
    ingredient_name = serializers.CharField(max_length=200)
    quantity = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        allow_null=True,
    )
    unit = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=64,
    )


class UpdateRecipeItemSerializer(serializers.Serializer):
    ingredient_name = serializers.CharField(required=False, max_length=200)
    quantity = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        allow_null=True,
    )
    unit = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=64,
    )

    def validate(self, attrs):
        data = self.initial_data
        if not isinstance(data, dict):
            raise serializers.ValidationError("Invalid payload.")
        keys = ("ingredient_name", "quantity", "unit")
        if not any(k in data for k in keys):
            raise serializers.ValidationError(
                "Provide at least one of: ingredient_name, quantity, unit.",
            )
        return attrs


class RemoveDishSerializer(serializers.Serializer):
    confirm_strip_menu_and_schedule = serializers.BooleanField(
        required=False,
        default=False,
    )


class ScheduleDateRangeQuerySerializer(serializers.Serializer):
    """Inclusive `start_date` and `end_date` (ISO dates)."""

    start_date = serializers.DateField()
    end_date = serializers.DateField()


class ScheduleMealWriteSerializer(serializers.Serializer):
    date = serializers.DateField()
    mealtime = serializers.CharField(max_length=200)
    dish_name = serializers.CharField(max_length=200)
    leftovers = serializers.BooleanField(required=False, default=False)


class ScheduledMealDishLeftoversPatchSerializer(serializers.Serializer):
    leftovers = serializers.BooleanField()


class MenuDishEntryWriteSerializer(serializers.Serializer):
    dish_id = serializers.UUIDField()
    leftovers = serializers.BooleanField(required=False, default=False)


class MenuMealWriteNestedSerializer(serializers.Serializer):
    mealtime = serializers.CharField(max_length=200)
    dish_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
    )
    dishes = MenuDishEntryWriteSerializer(many=True, required=False)

    def validate(self, attrs):
        dish_ids = attrs.pop("dish_ids", None)
        dishes = attrs.pop("dishes", None)
        if dishes is not None and dish_ids is not None:
            raise serializers.ValidationError(
                "Provide either dish_ids or dishes, not both.",
            )
        if dishes is not None:
            if len(dishes) < 1:
                raise serializers.ValidationError(
                    {"dishes": "Each meal must include at least one dish."},
                )
            resolved = [
                {
                    "dish_id": e["dish_id"],
                    "leftovers": bool(e.get("leftovers", False)),
                }
                for e in dishes
            ]
        elif dish_ids is not None:
            if len(dish_ids) < 1:
                raise serializers.ValidationError(
                    {"dish_ids": "Each meal must include at least one dish."},
                )
            resolved = [{"dish_id": i, "leftovers": False} for i in dish_ids]
        else:
            raise serializers.ValidationError(
                "Each meal must include dish_ids or dishes.",
            )
        attrs["dishes_resolved"] = resolved
        return attrs


class MenuDayWriteNestedSerializer(serializers.Serializer):
    meals = MenuMealWriteNestedSerializer(many=True)

    def validate_meals(self, value):
        if len(value) < 1:
            raise serializers.ValidationError(
                "Each menu day must have at least one meal.",
            )
        return value


class CreateMenuSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    days = MenuDayWriteNestedSerializer(many=True)

    def validate_days(self, value):
        if len(value) < 1:
            raise serializers.ValidationError("Menu must have at least one day.")
        return value


class UpdateMenuSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False)
    days = MenuDayWriteNestedSerializer(many=True, required=False)

    def validate(self, attrs):
        data = self.initial_data
        if not isinstance(data, dict):
            raise serializers.ValidationError("Invalid payload.")
        if "name" not in data and "days" not in data:
            raise serializers.ValidationError("Provide at least one of: name, days.")
        if "days" in data and not data["days"]:
            raise serializers.ValidationError(
                {"days": "Provide at least one day when updating days."},
            )
        return attrs


class ApplyMenuSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    overwrite_existing = serializers.BooleanField()


class CreateShoppingListSerializer(serializers.Serializer):
    name = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True,
        default="",
    )


class PatchShoppingListSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=True, allow_blank=True)


class AddShoppingListItemSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    quantity = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        allow_null=True,
    )
    unit = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=64,
    )


class UpdateShoppingListItemSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=200)
    quantity = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        allow_null=True,
    )
    unit = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=64,
    )

    def validate(self, attrs):
        data = self.initial_data
        if not isinstance(data, dict):
            raise serializers.ValidationError("Invalid payload.")
        if not any(k in data for k in ("name", "quantity", "unit")):
            raise serializers.ValidationError(
                "Provide at least one of: name, quantity, unit.",
            )
        return attrs


class ImportScheduleToShoppingListSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()
