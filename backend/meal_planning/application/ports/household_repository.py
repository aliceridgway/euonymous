"""Persistence port for household aggregate (implemented in infrastructure)."""

from typing import Protocol
from uuid import UUID

from meal_planning.application.dto.household import (
    LeaveHouseholdResultDTO,
    MembershipDTO,
)


class HouseholdRepositoryPort(Protocol):
    def create_household_as_owner(self, *, user_id: int, name: str) -> UUID:
        """Create household + owner member; set primary if user has none."""

    def list_memberships(self, *, user_id: int) -> list[MembershipDTO]:
        """Active households only."""

    def get_membership(
        self, *, user_id: int, household_id: UUID
    ) -> MembershipDTO | None:
        """Return membership if user belongs to active household."""

    def set_primary_household(self, *, user_id: int, household_id: UUID) -> None:
        """User must be a member of the household."""

    def invite_member(
        self, *, inviter_user_id: int, household_id: UUID, invitee_email: str
    ) -> tuple[str, UUID]:
        """Owner only. Returns (plain_token, invitation_id). Raises domain errors."""

    def accept_invitation(
        self, *, user_id: int, user_email: str, token: str
    ) -> tuple[UUID, bool]:
        """Returns (household_id, created_new_membership).

        Idempotent when the user is already a member.
        """

    def leave_household(
        self,
        *,
        user_id: int,
        household_id: UUID,
        successor_member_id: UUID | None,
    ) -> LeaveHouseholdResultDTO:
        """Apply leave rules and primary-household follow-up."""
