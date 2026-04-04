"""Django ORM implementation of household membership persistence."""

import secrets
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.base_user import BaseUserManager
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from meal_planning.application.dto.household import (
    LeaveHouseholdResultDTO,
    MembershipDTO,
)
from meal_planning.application.ports.household_repository import HouseholdRepositoryPort
from meal_planning.domain.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from meal_planning.infrastructure.orm.models import (
    Household,
    Invitation,
    Member,
    MemberRole,
)

User = get_user_model()


def _membership_dto(m: Member) -> MembershipDTO:
    return MembershipDTO(
        household_id=m.household_id,
        household_name=m.household.name,
        role=m.role,
        member_id=m.id,
    )


class DjangoHouseholdRepository(HouseholdRepositoryPort):
    """Transactional household / member / invitation operations."""

    def create_household_as_owner(self, *, user_id: int, name: str) -> UUID:
        cleaned = name.strip()
        if not cleaned:
            raise ValidationError("Household name is required.")
        with transaction.atomic():
            household = Household.objects.create(name=cleaned)
            Member.objects.create(
                user_id=user_id,
                household=household,
                role=MemberRole.OWNER,
            )
            user = User.objects.select_for_update().get(pk=user_id)
            if user.primary_household_id is None:
                user.primary_household = household
                user.save(update_fields=["primary_household"])
            return household.id

    def list_memberships(self, *, user_id: int) -> list[MembershipDTO]:
        qs = (
            Member.objects.filter(user_id=user_id, household__is_active=True)
            .select_related("household")
            .order_by("household__name")
        )
        return [_membership_dto(m) for m in qs]

    def get_membership(
        self, *, user_id: int, household_id: UUID
    ) -> MembershipDTO | None:
        m = (
            Member.objects.filter(
                user_id=user_id,
                household_id=household_id,
                household__is_active=True,
            )
            .select_related("household")
            .first()
        )
        return _membership_dto(m) if m else None

    def set_primary_household(self, *, user_id: int, household_id: UUID) -> None:
        ok = Member.objects.filter(
            user_id=user_id,
            household_id=household_id,
            household__is_active=True,
        ).exists()
        if not ok:
            raise ForbiddenError(
                "You can only set primary household to one you belong to.",
            )
        User.objects.filter(pk=user_id).update(primary_household_id=household_id)

    def invite_member(
        self, *, inviter_user_id: int, household_id: UUID, invitee_email: str
    ) -> tuple[str, UUID]:
        inviter = (
            Member.objects.filter(
                user_id=inviter_user_id,
                household_id=household_id,
                household__is_active=True,
            )
            .select_related("household")
            .first()
        )
        if not inviter:
            raise NotFoundError("Household not found.")
        if inviter.role != MemberRole.OWNER:
            raise ForbiddenError("Only the household owner can send invitations.")

        email = BaseUserManager.normalize_email(invitee_email)
        if not email:
            raise ValidationError("A valid email is required.")

        if Member.objects.filter(
            household_id=household_id, user__email__iexact=email
        ).exists():
            raise ConflictError("That user is already a member of this household.")

        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(
            days=int(getattr(settings, "INVITATION_EXPIRY_DAYS", 7)),
        )
        try:
            invitation = Invitation.objects.create(
                household_id=household_id,
                email=email,
                token=token,
                expires_at=expires_at,
            )
        except IntegrityError as e:
            raise ConflictError(
                "An invitation is already pending for this email address.",
            ) from e

        self._send_invitation_email(
            invitee_email=email,
            household_name=inviter.household.name,
            token=token,
        )
        return token, invitation.id

    def _send_invitation_email(
        self, *, invitee_email: str, household_name: str, token: str
    ) -> None:
        base = getattr(settings, "FRONTEND_URL", "").rstrip("/")
        if base:
            link = f"{base}/invite?token={token}"
        else:
            link = f"(set FRONTEND_URL) token={token}"
        subject = f"Invitation to join household “{household_name}” on Euonymous"
        body = (
            f"You have been invited to join the household “{household_name}”.\n\n"
            f"Open this link to accept (sign in with {invitee_email}):\n{link}\n"
        )
        send_mail(
            subject,
            body,
            getattr(settings, "DEFAULT_FROM_EMAIL", "webmaster@localhost"),
            [invitee_email],
            fail_silently=False,
        )

    def accept_invitation(
        self, *, user_id: int, user_email: str, token: str
    ) -> tuple[UUID, bool]:
        inv = Invitation.objects.select_related("household").filter(token=token).first()
        if not inv:
            raise NotFoundError("Invalid invitation token.")
        if inv.accepted_at is not None:
            raise ConflictError("This invitation has already been used.")
        if timezone.now() > inv.expires_at:
            raise ValidationError("This invitation has expired.")

        expected = BaseUserManager.normalize_email(inv.email)
        actual = BaseUserManager.normalize_email(user_email)
        if expected != actual:
            raise ForbiddenError(
                "This invitation was sent to a different email address. "
                "Sign in with the invited email to accept.",
            )

        already = Member.objects.filter(
            user_id=user_id,
            household_id=inv.household_id,
        ).exists()
        if already:
            Invitation.objects.filter(pk=inv.pk).update(
                accepted_at=timezone.now(),
            )
            return inv.household_id, False

        with transaction.atomic():
            Member.objects.create(
                user_id=user_id,
                household_id=inv.household_id,
                role=MemberRole.MEMBER,
            )
            Invitation.objects.filter(pk=inv.pk).update(accepted_at=timezone.now())
            user_locked = User.objects.select_for_update().get(pk=user_id)
            if user_locked.primary_household_id is None and inv.household.is_active:
                user_locked.primary_household_id = inv.household_id
                user_locked.save(update_fields=["primary_household"])

        return inv.household_id, True

    def leave_household(
        self,
        *,
        user_id: int,
        household_id: UUID,
        successor_member_id: UUID | None,
    ) -> LeaveHouseholdResultDTO:
        with transaction.atomic():
            member = (
                Member.objects.select_related("household")
                .filter(
                    user_id=user_id,
                    household_id=household_id,
                    household__is_active=True,
                )
                .select_for_update(of=["self"])
                .first()
            )
            if not member:
                raise NotFoundError("Household not found.")

            household = Household.objects.select_for_update().get(pk=household_id)
            other_members = (
                Member.objects.filter(household_id=household_id)
                .exclude(pk=member.pk)
                .select_for_update(of=["self"])
            )
            other_count = other_members.count()

            primary_reset_required = False
            remaining_ids: list[UUID] = []

            if other_count == 0:
                household.is_active = False
                household.save(update_fields=["is_active"])
                member.delete()
            elif member.role == MemberRole.OWNER:
                if successor_member_id is None:
                    raise ValidationError(
                        "As owner you must nominate another member to become owner "
                        "before leaving.",
                        code="successor_required",
                    )
                successor = (
                    Member.objects.select_for_update(of=["self"])
                    .filter(pk=successor_member_id, household_id=household_id)
                    .exclude(user_id=user_id)
                    .first()
                )
                if not successor:
                    raise ValidationError("Invalid successor_member_id.")
                successor.role = MemberRole.OWNER
                successor.save(update_fields=["role"])
                member.delete()
            else:
                member.delete()

            user = User.objects.select_for_update().get(pk=user_id)
            if user.primary_household_id == household_id:
                User.objects.filter(pk=user_id).update(primary_household=None)
                remaining = list(
                    Member.objects.filter(
                        user_id=user_id,
                        household__is_active=True,
                    ).values_list("household_id", flat=True),
                )
                if len(remaining) == 1:
                    User.objects.filter(pk=user_id).update(
                        primary_household_id=remaining[0],
                    )
                elif len(remaining) > 1:
                    primary_reset_required = True
                    remaining_ids = [UUID(str(x)) for x in remaining]

        return LeaveHouseholdResultDTO(
            left=True,
            primary_household_selection_required=primary_reset_required,
            remaining_household_ids=remaining_ids,
        )
