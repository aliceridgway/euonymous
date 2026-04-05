"""Domain-specific errors (framework-independent)."""


class DomainError(Exception):
    """Base class for domain-layer errors."""

    code: str = "domain_error"

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        if code:
            self.code = code


class NotFoundError(DomainError):
    code = "not_found"


class ForbiddenError(DomainError):
    code = "forbidden"


class ConflictError(DomainError):
    code = "conflict"


class ValidationError(DomainError):
    code = "validation_error"


class InvalidQuantity(ValidationError):
    code = "invalid_quantity"


class DuplicateDishName(ConflictError):
    code = "duplicate_dish_name"


class DuplicateDishOnMeal(ConflictError):
    code = "duplicate_dish_on_meal"


class RemoveDishReferencesRequireConfirmation(ConflictError):
    code = "remove_dish_confirmation_required"


class ApplyMenuRangeNotEmpty(ConflictError):
    code = "apply_menu_range_not_empty"
