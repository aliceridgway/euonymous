"""Data transfer objects for household use cases."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class MembershipDTO:
    household_id: UUID
    household_name: str
    role: str
    member_id: UUID


@dataclass(frozen=True, slots=True)
class LeaveHouseholdResultDTO:
    left: bool
    primary_household_selection_required: bool
    remaining_household_ids: list[UUID]
