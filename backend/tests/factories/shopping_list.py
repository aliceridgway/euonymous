from decimal import Decimal

import factory

from meal_planning.infrastructure.orm.models import ShoppingList, ShoppingListItem

from .household import HouseholdFactory


class ShoppingListFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ShoppingList

    household = factory.SubFactory(HouseholdFactory)
    name = factory.Sequence(lambda n: f"List {n}")


class ShoppingListItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ShoppingListItem

    shopping_list = factory.SubFactory(ShoppingListFactory)
    name = factory.Sequence(lambda n: f"Item {n}")
    quantity = Decimal("1")
    unit = None
