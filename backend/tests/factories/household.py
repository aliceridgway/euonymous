import uuid
from datetime import timedelta

import factory
from django.utils import timezone

from meal_planning.infrastructure.orm.models import (
    Household,
    Invitation,
    Member,
    MemberRole,
)

from .user import UserFactory


class HouseholdFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Household

    name = factory.Sequence(lambda n: f"Household {n}")
    is_active = True


class MemberFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Member

    user = factory.SubFactory(UserFactory)
    household = factory.SubFactory(HouseholdFactory)
    role = MemberRole.MEMBER


class InvitationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Invitation

    household = factory.SubFactory(HouseholdFactory)
    email = factory.Sequence(lambda n: f"invitee{n}@example.com")
    token = factory.LazyFunction(lambda: uuid.uuid4().hex + uuid.uuid4().hex)
    expires_at = factory.LazyFunction(
        lambda: timezone.now() + timedelta(days=7),
    )
