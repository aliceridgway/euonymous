"""Household membership use cases (thin orchestration over repository port)."""

from uuid import UUID

from meal_planning.application.dto.household import (
    LeaveHouseholdResultDTO,
    MembershipDTO,
)
from meal_planning.application.ports.household_repository import HouseholdRepositoryPort
from meal_planning.domain.exceptions import ValidationError


def create_household(repo: HouseholdRepositoryPort, *, user_id: int, name: str) -> UUID:
    cleaned = (name or "").strip()
    if not cleaned:
        raise ValidationError("Household name is required.")
    return repo.create_household_as_owner(user_id=user_id, name=cleaned)


def list_memberships(
    repo: HouseholdRepositoryPort, *, user_id: int
) -> list[MembershipDTO]:
    return repo.list_memberships(user_id=user_id)


def get_membership(
    repo: HouseholdRepositoryPort, *, user_id: int, household_id: UUID
) -> MembershipDTO | None:
    return repo.get_membership(user_id=user_id, household_id=household_id)


def set_primary_household(
    repo: HouseholdRepositoryPort, *, user_id: int, household_id: UUID
) -> None:
    repo.set_primary_household(user_id=user_id, household_id=household_id)


def invite_member(
    repo: HouseholdRepositoryPort,
    *,
    inviter_user_id: int,
    household_id: UUID,
    email: str,
) -> tuple[str, UUID]:
    return repo.invite_member(
        inviter_user_id=inviter_user_id,
        household_id=household_id,
        invitee_email=email,
    )


def accept_invitation(
    repo: HouseholdRepositoryPort, *, user_id: int, user_email: str, token: str
) -> tuple[UUID, bool]:
    cleaned = (token or "").strip()
    if not cleaned:
        raise ValidationError("Invitation token is required.")
    return repo.accept_invitation(user_id=user_id, user_email=user_email, token=cleaned)


def leave_household(
    repo: HouseholdRepositoryPort,
    *,
    user_id: int,
    household_id: UUID,
    successor_member_id: UUID | None,
) -> LeaveHouseholdResultDTO:
    return repo.leave_household(
        user_id=user_id,
        household_id=household_id,
        successor_member_id=successor_member_id,
    )
