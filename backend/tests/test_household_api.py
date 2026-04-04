from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from meal_planning.infrastructure.orm.models import (
    Household,
    Member,
    MemberRole,
)
from tests.factories.household import HouseholdFactory, InvitationFactory, MemberFactory
from tests.factories.user import UserFactory


@pytest.fixture
def api_client():
    return APIClient()


def bearer(api_client: APIClient, user):
    res = api_client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "testpass123"},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    return res.data["access"]


@pytest.mark.django_db
class TestHouseholdCreateAndList:
    def test_create_household_owner_and_primary(self, api_client):
        user = UserFactory()
        token = bearer(api_client, user)
        res = api_client.post(
            "/api/v1/households/",
            {"name": "Campkin Home"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_201_CREATED
        hid = res.data["id"]
        hh = Household.objects.get(pk=hid)
        assert hh.name == "Campkin Home"
        assert hh.is_active
        m = Member.objects.get(household=hh, user=user)
        assert m.role == MemberRole.OWNER
        user.refresh_from_db()
        assert str(user.primary_household_id) == hid

        lst = api_client.get(
            "/api/v1/households/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert lst.status_code == status.HTTP_200_OK
        assert len(lst.data) == 1
        assert lst.data[0]["name"] == "Campkin Home"
        assert lst.data[0]["role"] == MemberRole.OWNER

    def test_list_excludes_deactivated_household(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory(is_active=False)
        MemberFactory(user=user, household=hh, role=MemberRole.OWNER)
        token = bearer(api_client, user)
        lst = api_client.get(
            "/api/v1/households/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert lst.status_code == status.HTTP_200_OK
        assert lst.data == []


@pytest.mark.django_db
class TestInvite:
    def test_owner_invite_sends_email(self, api_client):
        mail.outbox.clear()
        owner = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        token = bearer(api_client, owner)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/invitations/",
            {"email": "guest@example.com"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_201_CREATED
        assert len(mail.outbox) == 1
        assert "guest@example.com" in mail.outbox[0].to

    def test_member_cannot_invite(self, api_client):
        owner = UserFactory()
        member_user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        MemberFactory(user=member_user, household=hh, role=MemberRole.MEMBER)
        token = bearer(api_client, member_user)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/invitations/",
            {"email": "x@example.com"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_403_FORBIDDEN

    def test_duplicate_pending_invite_conflict(self, api_client):
        owner = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        token = bearer(api_client, owner)
        api_client.post(
            f"/api/v1/households/{hh.id}/invitations/",
            {"email": "dup@example.com"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        res = api_client.post(
            f"/api/v1/households/{hh.id}/invitations/",
            {"email": "dup@example.com"},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_409_CONFLICT


@pytest.mark.django_db
class TestAcceptInvitation:
    def test_accept_creates_member(self, api_client):
        owner = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        invitee = UserFactory(email="joiner@example.com")
        inv = InvitationFactory(
            household=hh,
            email="joiner@example.com",
            token="test-token-accept-1",
        )
        token = bearer(api_client, invitee)
        res = api_client.post(
            "/api/v1/invitations/accept/",
            {"token": inv.token},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.data["membership_created"] is True
        assert Member.objects.filter(user=invitee, household=hh).exists()

    def test_accept_wrong_email_forbidden(self, api_client):
        owner = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        other = UserFactory(email="other@example.com")
        inv = InvitationFactory(
            household=hh,
            email="target@example.com",
            token="test-token-wrong-email",
        )
        token = bearer(api_client, other)
        res = api_client.post(
            "/api/v1/invitations/accept/",
            {"token": inv.token},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_403_FORBIDDEN

    def test_accept_expired(self, api_client):
        user = UserFactory(email="late@example.com")
        hh = HouseholdFactory()
        inv = InvitationFactory(
            household=hh,
            email="late@example.com",
            expires_at=timezone.now() - timedelta(days=1),
            token="expired-token",
        )
        token = bearer(api_client, user)
        res = api_client.post(
            "/api/v1/invitations/accept/",
            {"token": inv.token},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_accept_idempotent_already_member(self, api_client):
        owner = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        invitee = UserFactory(email="twice@example.com")
        MemberFactory(user=invitee, household=hh, role=MemberRole.MEMBER)
        inv = InvitationFactory(
            household=hh,
            email="twice@example.com",
            token="idem-token",
        )
        token = bearer(api_client, invitee)
        res = api_client.post(
            "/api/v1/invitations/accept/",
            {"token": inv.token},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.data["membership_created"] is False


@pytest.mark.django_db
class TestLeaveHousehold:
    def test_non_owner_leave(self, api_client):
        owner = UserFactory()
        member_user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        MemberFactory(user=member_user, household=hh, role=MemberRole.MEMBER)
        member_user.primary_household = hh
        member_user.save(update_fields=["primary_household"])
        token = bearer(api_client, member_user)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/leave/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        assert not Member.objects.filter(user=member_user, household=hh).exists()
        member_user.refresh_from_db()
        assert member_user.primary_household_id is None

    def test_owner_leave_without_successor_bad_request(self, api_client):
        owner = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        other = UserFactory()
        MemberFactory(user=other, household=hh, role=MemberRole.MEMBER)
        token = bearer(api_client, owner)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/leave/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_owner_leave_transfers_ownership(self, api_client):
        owner = UserFactory()
        hh = HouseholdFactory()
        m_owner = MemberFactory(user=owner, household=hh, role=MemberRole.OWNER)
        successor_user = UserFactory()
        m_succ = MemberFactory(
            user=successor_user,
            household=hh,
            role=MemberRole.MEMBER,
        )
        token = bearer(api_client, owner)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/leave/",
            {"successor_member_id": str(m_succ.id)},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        m_succ.refresh_from_db()
        assert m_succ.role == MemberRole.OWNER
        assert not Member.objects.filter(pk=m_owner.pk).exists()

    def test_sole_member_leave_deactivates(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        MemberFactory(user=user, household=hh, role=MemberRole.OWNER)
        user.primary_household = hh
        user.save(update_fields=["primary_household"])
        token = bearer(api_client, user)
        res = api_client.post(
            f"/api/v1/households/{hh.id}/leave/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        hh.refresh_from_db()
        assert hh.is_active is False
        lst = api_client.get(
            "/api/v1/households/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert lst.data == []


@pytest.mark.django_db
class TestPrimaryHousehold:
    def test_patch_me_set_primary(self, api_client):
        user = UserFactory()
        hh1 = HouseholdFactory()
        hh2 = HouseholdFactory()
        MemberFactory(user=user, household=hh1, role=MemberRole.OWNER)
        MemberFactory(user=user, household=hh2, role=MemberRole.MEMBER)
        user.primary_household = hh1
        user.save(update_fields=["primary_household"])
        token = bearer(api_client, user)
        res = api_client.patch(
            "/api/v1/me/",
            {"primary_household_id": str(hh2.id)},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.data["primary_household_id"] == str(hh2.id)

    def test_patch_primary_not_member_forbidden(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        token = bearer(api_client, user)
        res = api_client.patch(
            "/api/v1/me/",
            {"primary_household_id": str(hh.id)},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestHouseholdDetail:
    def test_detail_404_when_not_member(self, api_client):
        user = UserFactory()
        hh = HouseholdFactory()
        token = bearer(api_client, user)
        res = api_client.get(
            f"/api/v1/households/{hh.id}/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND
