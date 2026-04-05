"""Normalisation and validation for shopping list merge keys (Phase 6)."""

from decimal import Decimal

from meal_planning.domain.exceptions import InvalidQuantity, ValidationError


def normalize_shopping_line_name(raw: str) -> str:
    """Trim; empty after trim is invalid."""
    n = (raw or "").strip()
    if not n:
        raise ValidationError("Name is required.")
    return n


def normalize_unit_bucket(raw: str | None) -> str | None:
    """NULL and blank string are the same “no unit” bucket for merge matching."""
    if raw is None:
        return None
    s = raw.strip()
    return s if s else None


def require_positive_quantity(q: Decimal) -> None:
    if q <= 0:
        raise InvalidQuantity("Quantity must be positive.")
