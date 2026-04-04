"""Map domain exceptions to DRF responses."""

from rest_framework import status
from rest_framework.response import Response

from meal_planning.domain.exceptions import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
)
from meal_planning.domain.exceptions import (
    ValidationError as DomainValidationError,
)


def domain_error_response(exc: DomainError) -> Response:
    if isinstance(exc, NotFoundError):
        st = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, ForbiddenError):
        st = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, ConflictError):
        st = status.HTTP_409_CONFLICT
    elif isinstance(exc, DomainValidationError):
        st = status.HTTP_400_BAD_REQUEST
    else:
        st = status.HTTP_400_BAD_REQUEST
    body = {"detail": str(exc), "code": getattr(exc, "code", "domain_error")}
    return Response(body, status=st)
