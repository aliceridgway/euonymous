"""Recipe quantity rules (positive when present)."""

from decimal import Decimal, InvalidOperation

from meal_planning.domain.exceptions import InvalidQuantity


def validate_optional_positive_quantity(value: Decimal | None) -> None:
    """Raise InvalidQuantity if value is present and not strictly positive."""
    if value is None:
        return
    if not isinstance(value, Decimal):
        try:
            value = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError) as e:
            raise InvalidQuantity("Quantity must be a number.") from e
    if value <= 0:
        raise InvalidQuantity("Quantity must be positive when provided.")
