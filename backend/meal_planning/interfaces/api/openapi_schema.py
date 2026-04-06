"""Serializers used only for drf-spectacular (response/request documentation)."""

from rest_framework import serializers


class AccessTokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()


class IdResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()


class InvitationCreatedSerializer(serializers.Serializer):
    invitation_id = serializers.UUIDField()


class MembershipSerializer(serializers.Serializer):
    household_id = serializers.UUIDField()
    household_name = serializers.CharField()
    role = serializers.CharField()
    member_id = serializers.UUIDField()


class MeResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField()
    primary_household_id = serializers.UUIDField(allow_null=True)
    memberships = MembershipSerializer(many=True)


class HouseholdRowSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    role = serializers.CharField()
    member_id = serializers.UUIDField()


class OtherMemberSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()
    email = serializers.EmailField()


class HouseholdDetailResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    role = serializers.CharField()
    member_id = serializers.UUIDField()
    other_members = OtherMemberSerializer(many=True)


class LeaveHouseholdResponseSerializer(serializers.Serializer):
    left = serializers.BooleanField()
    primary_household_selection_required = serializers.BooleanField()
    remaining_household_ids = serializers.ListField(child=serializers.CharField())


class AcceptInvitationResponseSerializer(serializers.Serializer):
    household_id = serializers.UUIDField()
    membership_created = serializers.BooleanField()


class DomainErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()
    code = serializers.CharField()


class DishNameIdSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()


class RecipeItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    ingredient_id = serializers.UUIDField()
    ingredient_name = serializers.CharField()
    quantity = serializers.DecimalField(
        max_digits=12, decimal_places=4, allow_null=True
    )
    unit = serializers.CharField(allow_null=True, allow_blank=True)
    position = serializers.IntegerField()


class RecipeNestedSerializer(serializers.Serializer):
    method = serializers.CharField(allow_null=True, allow_blank=True)
    url = serializers.CharField(allow_null=True, allow_blank=True)
    items = RecipeItemSerializer(many=True)


class DishDetailResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    recipe = RecipeNestedSerializer()


class RecipeItemCreatedSerializer(serializers.Serializer):
    id = serializers.UUIDField()


class ScheduleDishSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    scheduled_meal_dish_id = serializers.UUIDField()
    leftovers = serializers.BooleanField()


class ScheduleMealSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    mealtime = serializers.CharField()
    dishes = ScheduleDishSerializer(many=True)


class ScheduleDaySerializer(serializers.Serializer):
    date = serializers.DateField()
    meals = ScheduleMealSerializer(many=True)


class ScheduleRangeResponseSerializer(serializers.Serializer):
    days = ScheduleDaySerializer(many=True)


class MenuSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    day_count = serializers.IntegerField()


class MenuDishSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    leftovers = serializers.BooleanField()


class MenuMealReadSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    mealtime = serializers.CharField()
    dishes = MenuDishSerializer(many=True)


class MenuDayReadSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    position = serializers.IntegerField()
    meals = MenuMealReadSerializer(many=True)


class MenuDetailResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    days = MenuDayReadSerializer(many=True)


class ShoppingListSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    item_count = serializers.IntegerField()
    updated_at = serializers.DateTimeField()


class ShoppingListItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=4)
    unit = serializers.CharField(allow_null=True, allow_blank=True)


class ShoppingListDetailResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    updated_at = serializers.DateTimeField()
    items = ShoppingListItemSerializer(many=True)
