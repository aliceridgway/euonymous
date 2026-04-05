"""Django ORM implementation of repertoire persistence."""

from decimal import Decimal
from uuid import UUID

from django.db import IntegrityError, transaction
from django.db.models import Max, Prefetch
from django.utils import timezone

from meal_planning.application.dto.repertoire import (
    DishDetailDTO,
    DishSummaryDTO,
    RecipeLineDTO,
)
from meal_planning.application.ports.repertoire_repository import (
    RepertoireRepositoryPort,
)
from meal_planning.domain.exceptions import (
    DuplicateDishName,
    NotFoundError,
    ValidationError,
)
from meal_planning.domain.quantity import validate_optional_positive_quantity
from meal_planning.infrastructure.orm.models import Dish, Ingredient, Recipe, RecipeItem


def _normalize_catalog_name(raw: str) -> str:
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValidationError("Name is required.")
    return cleaned


def _normalize_optional_unit(raw: str | None) -> str | None:
    if raw is None:
        return None
    u = raw.strip()
    return u if u else None


class DjangoRepertoireRepository(RepertoireRepositoryPort):
    def create_dish(self, *, household_id: UUID, name: str) -> UUID:
        cleaned = _normalize_catalog_name(name)
        try:
            with transaction.atomic():
                dish = Dish.objects.create(household_id=household_id, name=cleaned)
                Recipe.objects.create(dish=dish)
                return dish.id
        except IntegrityError as e:
            raise DuplicateDishName(
                "A dish with this name already exists in the household.",
            ) from e

    def get_or_create_active_dish_by_name(
        self,
        *,
        household_id: UUID,
        name: str,
    ) -> UUID:
        cleaned = _normalize_catalog_name(name)
        existing = (
            Dish.objects.filter(household_id=household_id)
            .filter(name__iexact=cleaned)
            .first()
        )
        if existing:
            return existing.id
        try:
            return self.create_dish(household_id=household_id, name=cleaned)
        except DuplicateDishName:
            found = (
                Dish.objects.filter(household_id=household_id)
                .filter(name__iexact=cleaned)
                .first()
            )
            if found:
                return found.id
            raise

    def update_dish_name(self, *, household_id: UUID, dish_id: UUID, name: str) -> None:
        cleaned = _normalize_catalog_name(name)
        dish = Dish.objects.filter(pk=dish_id, household_id=household_id).first()
        if not dish:
            raise NotFoundError("Dish not found.")
        dish.name = cleaned
        try:
            dish.save(update_fields=["name"])
        except IntegrityError as e:
            raise DuplicateDishName(
                "A dish with this name already exists in the household.",
            ) from e

    def list_dishes(self, *, household_id: UUID) -> list[DishSummaryDTO]:
        rows = Dish.objects.filter(household_id=household_id).order_by("name")
        return [DishSummaryDTO(id=d.id, name=d.name) for d in rows]

    def get_dish_detail(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
    ) -> DishDetailDTO | None:
        dish = (
            Dish.objects.filter(pk=dish_id, household_id=household_id)
            .select_related("recipe")
            .first()
        )
        if not dish:
            return None
        recipe = dish.recipe
        items_qs = (
            recipe.items.select_related("ingredient").order_by("position", "id").all()
        )
        lines = tuple(
            RecipeLineDTO(
                id=ri.id,
                ingredient_id=ri.ingredient_id,
                ingredient_name=ri.ingredient.name,
                quantity=ri.quantity,
                unit=ri.unit,
                position=ri.position,
            )
            for ri in items_qs
        )
        return DishDetailDTO(
            id=dish.id,
            name=dish.name,
            method=recipe.method or "",
            url=recipe.url or "",
            items=lines,
        )

    def recipe_lines_by_dish_id(
        self,
        *,
        household_id: UUID,
        dish_ids: frozenset[UUID],
    ) -> dict[UUID, tuple[RecipeLineDTO, ...]]:
        if not dish_ids:
            return {}
        prefetch_items = Prefetch(
            "recipe__items",
            queryset=RecipeItem.objects.select_related("ingredient").order_by(
                "position",
                "id",
            ),
        )
        dishes = (
            Dish.objects.filter(
                pk__in=dish_ids,
                household_id=household_id,
                deleted_at__isnull=True,
            )
            .select_related("recipe")
            .prefetch_related(prefetch_items)
        )
        out: dict[UUID, tuple[RecipeLineDTO, ...]] = {}
        for dish in dishes:
            recipe = getattr(dish, "recipe", None)
            if not recipe:
                out[dish.id] = ()
                continue
            lines = tuple(
                RecipeLineDTO(
                    id=ri.id,
                    ingredient_id=ri.ingredient_id,
                    ingredient_name=ri.ingredient.name,
                    quantity=ri.quantity,
                    unit=ri.unit,
                    position=ri.position,
                )
                for ri in recipe.items.all()
            )
            out[dish.id] = lines
        return out

    def _resolve_ingredient(self, *, household_id: UUID, name: str) -> Ingredient:
        cleaned = _normalize_catalog_name(name)
        existing = (
            Ingredient.objects.filter(household_id=household_id)
            .filter(name__iexact=cleaned)
            .first()
        )
        if existing:
            return existing
        try:
            return Ingredient.objects.create(household_id=household_id, name=cleaned)
        except IntegrityError:
            found = (
                Ingredient.objects.filter(household_id=household_id)
                .filter(name__iexact=cleaned)
                .first()
            )
            if found:
                return found
            raise

    def add_recipe_item(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
        ingredient_name: str,
        quantity: Decimal | None,
        unit: str | None,
    ) -> UUID:
        validate_optional_positive_quantity(quantity)
        dish = Dish.objects.filter(pk=dish_id, household_id=household_id).first()
        if not dish:
            raise NotFoundError("Dish not found.")
        recipe = Recipe.objects.filter(dish_id=dish.id).first()
        if not recipe:
            raise NotFoundError("Recipe not found.")
        ing = self._resolve_ingredient(household_id=household_id, name=ingredient_name)
        pos = RecipeItem.objects.filter(recipe_id=recipe.id).aggregate(
            m=Max("position"),
        )["m"]
        next_pos = (pos or 0) + 1
        u = _normalize_optional_unit(unit)
        item = RecipeItem.objects.create(
            recipe=recipe,
            ingredient=ing,
            quantity=quantity,
            unit=u,
            position=next_pos,
        )
        return item.id

    def update_recipe_item(
        self,
        *,
        household_id: UUID,
        recipe_item_id: UUID,
        ingredient_name: str | None = None,
        set_ingredient_name: bool = False,
        quantity: Decimal | None = None,
        set_quantity: bool = False,
        unit: str | None = None,
        set_unit: bool = False,
    ) -> None:
        item = (
            RecipeItem.objects.filter(pk=recipe_item_id)
            .select_related("recipe__dish")
            .first()
        )
        if not item or item.recipe.dish.household_id != household_id:
            raise NotFoundError("Recipe line not found.")
        if set_quantity:
            validate_optional_positive_quantity(quantity)
            item.quantity = quantity
        if set_unit:
            item.unit = _normalize_optional_unit(unit)
        if set_ingredient_name:
            if ingredient_name is None:
                raise ValidationError("Ingredient name is required.")
            ing = self._resolve_ingredient(
                household_id=household_id,
                name=ingredient_name,
            )
            item.ingredient = ing
        if not (set_ingredient_name or set_quantity or set_unit):
            return
        item.save()

    def remove_recipe_item(self, *, household_id: UUID, recipe_item_id: UUID) -> None:
        item = (
            RecipeItem.objects.filter(pk=recipe_item_id)
            .select_related("recipe__dish")
            .first()
        )
        if not item or item.recipe.dish.household_id != household_id:
            raise NotFoundError("Recipe line not found.")
        item.delete()

    def set_recipe_method(
        self, *, household_id: UUID, dish_id: UUID, method: str | None
    ) -> None:
        recipe = self._require_recipe(household_id=household_id, dish_id=dish_id)
        if method is None:
            recipe.method = ""
        else:
            recipe.method = (method or "").strip()
        recipe.save(update_fields=["method"])

    def set_recipe_url(
        self,
        *,
        household_id: UUID,
        dish_id: UUID,
        url: str | None,
    ) -> None:
        recipe = self._require_recipe(household_id=household_id, dish_id=dish_id)
        if url is None:
            recipe.url = ""
        else:
            recipe.url = url.strip()
        recipe.save(update_fields=["url"])

    def _require_recipe(self, *, household_id: UUID, dish_id: UUID) -> Recipe:
        dish = Dish.objects.filter(pk=dish_id, household_id=household_id).first()
        if not dish:
            raise NotFoundError("Dish not found.")
        recipe = Recipe.objects.filter(dish_id=dish.id).first()
        if not recipe:
            raise NotFoundError("Recipe not found.")
        return recipe

    def assert_active_dishes_in_household(
        self,
        *,
        household_id: UUID,
        dish_ids: frozenset[UUID],
    ) -> None:
        if not dish_ids:
            return
        n = Dish.objects.filter(
            pk__in=dish_ids,
            household_id=household_id,
            deleted_at__isnull=True,
        ).count()
        if n != len(dish_ids):
            raise ValidationError(
                "One or more dishes are missing or no longer in your repertoire.",
            )

    def soft_delete_dish(self, *, household_id: UUID, dish_id: UUID) -> None:
        dish = Dish.objects.filter(pk=dish_id, household_id=household_id).first()
        if not dish:
            raise NotFoundError("Dish not found.")
        now = timezone.now()
        dish.deleted_at = now
        dish.save(update_fields=["deleted_at"])
