"""Django ORM implementation of shopping list persistence."""

from decimal import Decimal
from uuid import UUID

from django.db.models import Count, Q
from django.utils import timezone

from meal_planning.application.dto.shopping_list import (
    ShoppingListDetailDTO,
    ShoppingListItemReadDTO,
    ShoppingListSummaryDTO,
)
from meal_planning.application.ports.shopping_list_repository import (
    ShoppingListRepositoryPort,
)
from meal_planning.domain.exceptions import NotFoundError
from meal_planning.domain.shopping_list_normalization import (
    normalize_shopping_line_name,
    normalize_unit_bucket,
    require_positive_quantity,
)
from meal_planning.infrastructure.orm.models import ShoppingList, ShoppingListItem


class DjangoShoppingListRepository(ShoppingListRepositoryPort):
    def create_list(self, *, household_id: UUID, name: str) -> UUID:
        row = ShoppingList.objects.create(household_id=household_id, name=name or "")
        return row.id

    def list_exists_for_household(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
    ) -> bool:
        return ShoppingList.objects.filter(
            pk=list_id,
            household_id=household_id,
        ).exists()

    def list_summaries(self, *, household_id: UUID) -> list[ShoppingListSummaryDTO]:
        rows = (
            ShoppingList.objects.filter(household_id=household_id)
            .annotate(item_count=Count("items"))
            .order_by("-updated_at", "id")
        )
        return [
            ShoppingListSummaryDTO(
                id=r.id,
                name=r.name,
                item_count=r.item_count,
                updated_at=r.updated_at,
            )
            for r in rows
        ]

    def get_detail(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
    ) -> ShoppingListDetailDTO | None:
        row = (
            ShoppingList.objects.filter(pk=list_id, household_id=household_id)
            .prefetch_related("items")
            .first()
        )
        if not row:
            return None
        items = tuple(
            ShoppingListItemReadDTO(
                id=i.id,
                name=i.name,
                quantity=i.quantity,
                unit=i.unit,
            )
            for i in row.items.all().order_by("id")
        )
        return ShoppingListDetailDTO(
            id=row.id,
            name=row.name,
            updated_at=row.updated_at,
            items=items,
        )

    def update_list_name(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
        name: str,
    ) -> None:
        updated = ShoppingList.objects.filter(
            pk=list_id,
            household_id=household_id,
        ).update(name=name, updated_at=timezone.now())
        if not updated:
            raise NotFoundError("Shopping list not found.")

    def delete_list(self, *, household_id: UUID, list_id: UUID) -> None:
        deleted, _ = ShoppingList.objects.filter(
            pk=list_id,
            household_id=household_id,
        ).delete()
        if not deleted:
            raise NotFoundError("Shopping list not found.")

    def _merge_key_filter(
        self,
        *,
        shopping_list_id: UUID,
        norm_name: str,
        norm_unit: str | None,
    ) -> Q:
        q = Q(shopping_list_id=shopping_list_id, name=norm_name)
        if norm_unit is None:
            return q & Q(unit__isnull=True)
        return q & Q(unit=norm_unit)

    def add_or_merge_item(
        self,
        *,
        household_id: UUID,
        list_id: UUID,
        name: str,
        quantity: Decimal,
        unit: str | None,
    ) -> None:
        require_positive_quantity(quantity)
        norm_name = normalize_shopping_line_name(name)
        norm_unit = normalize_unit_bucket(unit)
        if not ShoppingList.objects.filter(
            pk=list_id,
            household_id=household_id,
        ).exists():
            raise NotFoundError("Shopping list not found.")
        flt = self._merge_key_filter(
            shopping_list_id=list_id,
            norm_name=norm_name,
            norm_unit=norm_unit,
        )
        existing = ShoppingListItem.objects.filter(flt).first()
        now = timezone.now()
        if existing:
            existing.quantity = existing.quantity + quantity
            existing.save(update_fields=["quantity"])
        else:
            ShoppingListItem.objects.create(
                shopping_list_id=list_id,
                name=norm_name,
                quantity=quantity,
                unit=norm_unit,
            )
        ShoppingList.objects.filter(pk=list_id).update(updated_at=now)

    def update_item(
        self,
        *,
        household_id: UUID,
        item_id: UUID,
        name: str | None,
        name_set: bool,
        quantity: Decimal | None,
        quantity_set: bool,
        unit: str | None,
        unit_set: bool,
    ) -> None:
        item = (
            ShoppingListItem.objects.filter(pk=item_id)
            .select_related("shopping_list")
            .first()
        )
        if not item or item.shopping_list.household_id != household_id:
            raise NotFoundError("Shopping list item not found.")

        new_name = normalize_shopping_line_name(name) if name_set else item.name
        new_qty = quantity if quantity_set else item.quantity
        if unit_set:
            new_unit = normalize_unit_bucket(unit)
        else:
            new_unit = normalize_unit_bucket(item.unit)

        require_positive_quantity(new_qty)

        flt = self._merge_key_filter(
            shopping_list_id=item.shopping_list_id,
            norm_name=new_name,
            norm_unit=new_unit,
        )
        sibling = ShoppingListItem.objects.filter(flt).exclude(pk=item_id).first()
        now = timezone.now()
        if sibling:
            item.name = new_name
            item.quantity = new_qty + sibling.quantity
            item.unit = new_unit
            item.save(update_fields=["name", "quantity", "unit"])
            sibling.delete()
        else:
            item.name = new_name
            item.quantity = new_qty
            item.unit = new_unit
            item.save(update_fields=["name", "quantity", "unit"])
        ShoppingList.objects.filter(pk=item.shopping_list_id).update(updated_at=now)

    def delete_item(self, *, household_id: UUID, item_id: UUID) -> None:
        item = (
            ShoppingListItem.objects.filter(pk=item_id)
            .select_related("shopping_list")
            .first()
        )
        if not item or item.shopping_list.household_id != household_id:
            raise NotFoundError("Shopping list item not found.")
        list_id = item.shopping_list_id
        item.delete()
        ShoppingList.objects.filter(pk=list_id).update(updated_at=timezone.now())
