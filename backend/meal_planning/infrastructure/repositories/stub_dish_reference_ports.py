"""Phase 3 stubs: schedule/menu dish references (replaced in Phases 4–5)."""

from uuid import UUID


class NoOpScheduleDishReferencesPort:
    def has_references(self, *, household_id: UUID, dish_id: UUID) -> bool:
        return False

    def strip_references(self, *, household_id: UUID, dish_id: UUID) -> None:
        return None


class NoOpMenuDishReferencesPort:
    def has_references(self, *, household_id: UUID, dish_id: UUID) -> bool:
        return False

    def strip_references(self, *, household_id: UUID, dish_id: UUID) -> None:
        return None
