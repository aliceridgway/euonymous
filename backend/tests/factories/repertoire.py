import factory

from meal_planning.infrastructure.orm.models import Dish, Ingredient, Recipe, RecipeItem

from .household import HouseholdFactory


class IngredientFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Ingredient

    household = factory.SubFactory(HouseholdFactory)
    name = factory.Sequence(lambda n: f"Ingredient {n}")


class DishFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Dish
        skip_postgeneration_save = True

    household = factory.SubFactory(HouseholdFactory)
    name = factory.Sequence(lambda n: f"Dish {n}")
    deleted_at = None

    @factory.post_generation
    def ensure_recipe(obj, create, extracted, **kwargs):
        if create and extracted is not False:
            Recipe.objects.get_or_create(dish=obj)


class RecipeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Recipe

    dish = factory.SubFactory(DishFactory)
    method = ""
    url = ""


class RecipeItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = RecipeItem

    recipe = factory.SubFactory(RecipeFactory)
    ingredient = factory.LazyAttribute(
        lambda o: IngredientFactory(
            household=o.recipe.dish.household,
            name=f"Ing for {o.recipe.dish_id}",
        ),
    )
    quantity = None
    unit = None
    position = factory.Sequence(lambda n: n + 1)
