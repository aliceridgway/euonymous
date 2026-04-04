"""Cross-aggregate ports for dish usage on schedule and menus (Phase 4–5)."""

from typing import Protocol
from uuid import UUID


class ScheduleDishReferencesPort(Protocol):
    def has_references(self, *, household_id: UUID, dish_id: UUID) -> bool:
        """True if the dish is referenced on the household schedule."""

    def strip_references(self, *, household_id: UUID, dish_id: UUID) -> None:
        """Remove the dish from all scheduled meals (same transaction as caller)."""


class MenuDishReferencesPort(Protocol):
    def has_references(self, *, household_id: UUID, dish_id: UUID) -> bool:
        """True if the dish is referenced on any household menu."""

    def strip_references(self, *, household_id: UUID, dish_id: UUID) -> None:
        """Remove the dish from all menu meals (same transaction as caller)."""
