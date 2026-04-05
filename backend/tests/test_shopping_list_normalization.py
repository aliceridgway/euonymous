from decimal import Decimal

import pytest

from meal_planning.domain.exceptions import InvalidQuantity, ValidationError
from meal_planning.domain.shopping_list_normalization import (
    normalize_shopping_line_name,
    normalize_unit_bucket,
    require_positive_quantity,
)


def test_normalize_name_trims():
    assert normalize_shopping_line_name("  flour  ") == "flour"


def test_normalize_name_rejects_blank():
    with pytest.raises(ValidationError):
        normalize_shopping_line_name("   ")
    with pytest.raises(ValidationError):
        normalize_shopping_line_name("")


def test_unit_bucket_none_and_blank_equivalent():
    assert normalize_unit_bucket(None) is None
    assert normalize_unit_bucket("") is None
    assert normalize_unit_bucket("  ") is None


def test_unit_bucket_preserves_non_blank():
    assert normalize_unit_bucket(" kg ") == "kg"


def test_require_positive_quantity():
    require_positive_quantity(Decimal("0.001"))
    with pytest.raises(InvalidQuantity):
        require_positive_quantity(Decimal("0"))
    with pytest.raises(InvalidQuantity):
        require_positive_quantity(Decimal("-1"))
