"""Organisation, membership, invitation and RBAC API tests (Phase 1 PR-A)."""

import re
import uuid
from unittest.mock import patch

import pytest
from django.core import mail

from organizations.models import EmailDomain
from tests.conftest import extract_token_from_outbox

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _locmem_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


def _verified_client(api_client, make_user, email):
    user = make_user(email=email, verified=True)
    api_client.force_authenticate(user=user)
    return user


def test_creator_becomes_owner_and_multi_org_membership(api_client, make_user):
    owner = _verified_client(api_client, make_user, "owner@example.test")
    first = api_client.post("/api/v1/organisations", {"name": "Alpha Traders"}, format="json")
    assert first.status_code == 201
    first_id = first.json()["id"]

    second = api_client.post("/api/v1/organisations", {"name": "Beta Aggregators"}, format="json")
    assert second.status_code == 201

    mine = api_client.get("/api/v1/me/organisations")
    assert mine.status_code == 200
    names = {entry["name"] for entry in mine.json()}
    assert names == {"Alpha Traders", "Beta Aggregators"}
    assert all(entry["roles"] == ["Owner"] for entry in mine.json())

    members = api_client.get(f"/api/v1/organisations/{first_id}/members")
    assert members.status_code == 200
    assert len(members.json()) == 1
    assert members.json()[0]["user_email"] == owner.email


def test_unverified_user_cannot_create_organisation(api_client, make_user):
    user = make_user(email="unverified@example.test", verified=False)
    api_client.force_authenticate(user=user)
    response = api_client.post("/api/v1/organisations", {"name": "Too Soon"}, format="json")
    assert response.status_code == 403


def test_non_member_and_guessed_uuid_are_denied(api_client, make_user):
    _verified_client(api_client, make_user, "insider@example.test")
    org_id = api_client.post(
        "/api/v1/organisations", {"name": "Private Org"}, format="json"
    ).json()["id"]

    outsider = make_user(email="outsider@example.test", verified=True)
    api_client.force_authenticate(user=outsider)
    assert api_client.get(f"/api/v1/organisations/{org_id}").status_code == 403
    assert api_client.get(f"/api/v1/organisations/{org_id}/members").status_code == 403
    assert api_client.get(f"/api/v1/organisations/{uuid.uuid4()}").status_code == 403
    switch = api_client.post(
        "/api/v1/me/switch-organisation", {"organisation_id": org_id}, format="json"
    )
    assert switch.status_code == 403


def test_invitation_acceptance_and_email_match(api_client, make_user):
    _verified_client(api_client, make_user, "admin@example.test")
    org_id = api_client.post("/api/v1/organisations", {"name": "Invite Org"}, format="json").json()[
        "id"
    ]

    invite = api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "Invitee@Example.test"},
        format="json",
    )
    assert invite.status_code == 201
    assert invite.json()["email"] == "invitee@example.test"
    token = extract_token_from_outbox(0)

    # Wrong account (different email) cannot accept.
    # On PostgreSQL RLS hides invitations addressed to other emails, so
    # the response is the indistinguishable 400; on the SQLite fallback
    # (no RLS) the explicit email check returns 403. Either way it fails.
    wrong = make_user(email="wrong@example.test", verified=True)
    api_client.force_authenticate(user=wrong)
    wrong_status = api_client.post(
        "/api/v1/invitations/accept", {"token": token}, format="json"
    ).status_code
    assert wrong_status in (400, 403)

    invitee = make_user(email="invitee@example.test", verified=True)
    api_client.force_authenticate(user=invitee)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201
    assert accepted.json()["roles"] == ["General Member"]

    # Token is single-use.
    assert (
        api_client.post("/api/v1/invitations/accept", {"token": token}, format="json").status_code
        == 400
    )

    mine = api_client.get("/api/v1/me/organisations")
    assert any(entry["id"] == org_id for entry in mine.json())


def test_rbac_member_without_invite_permission_is_denied(api_client, make_user):
    _verified_client(api_client, make_user, "boss@example.test")
    org_id = api_client.post("/api/v1/organisations", {"name": "RBAC Org"}, format="json").json()[
        "id"
    ]
    api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "junior@example.test"},
        format="json",
    )
    token = extract_token_from_outbox(0)
    junior = make_user(email="junior@example.test", verified=True)
    api_client.force_authenticate(user=junior)
    assert (
        api_client.post("/api/v1/invitations/accept", {"token": token}, format="json").status_code
        == 201
    )

    # General Member may list members (read-only directory per the
    # permission catalogue) but cannot invite or rename the organisation.
    assert (
        api_client.post(
            f"/api/v1/organisations/{org_id}/invitations",
            {"email": "another@example.test"},
            format="json",
        ).status_code
        == 403
    )
    members = api_client.get(f"/api/v1/organisations/{org_id}/members")
    assert members.status_code == 200
    assert len(members.json()) == 2
    assert (
        api_client.patch(
            f"/api/v1/organisations/{org_id}", {"name": "Hijacked"}, format="json"
        ).status_code
        == 403
    )


def test_owner_cannot_invite_with_owner_role(api_client, make_user):
    _verified_client(api_client, make_user, "head@example.test")
    org_id = api_client.post("/api/v1/organisations", {"name": "Owner Org"}, format="json").json()[
        "id"
    ]
    roles = api_client.get(f"/api/v1/organisations/{org_id}/roles").json()
    owner_role = next(role for role in roles if role["system_key"] == "owner")
    response = api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "sneaky@example.test", "role_id": owner_role["id"]},
        format="json",
    )
    assert response.status_code == 400


def test_last_owner_protection_and_organisation_lifecycle(api_client, make_user):
    _verified_client(api_client, make_user, "sole@example.test")
    org_id = api_client.post("/api/v1/organisations", {"name": "Sole Org"}, format="json").json()[
        "id"
    ]
    members = api_client.get(f"/api/v1/organisations/{org_id}/members").json()
    membership_id = members[0]["id"]

    # The sole owner cannot revoke themselves via member removal.
    revoke = api_client.post(f"/api/v1/organisations/{org_id}/members/{membership_id}/revoke")
    assert revoke.status_code == 400

    suspend = api_client.post(f"/api/v1/organisations/{org_id}/suspend")
    assert suspend.status_code == 200
    assert suspend.json()["status"] == "suspended"
    # Suspended org denies ordinary operations.
    assert api_client.get(f"/api/v1/organisations/{org_id}/members").status_code == 403

    reactivate = api_client.post(f"/api/v1/organisations/{org_id}/reactivate")
    assert reactivate.status_code == 200
    assert reactivate.json()["status"] == "active"


def test_organisation_switching_sets_active_context(api_client, make_user):
    _verified_client(api_client, make_user, "switcher@example.test")
    first_id = api_client.post("/api/v1/organisations", {"name": "First"}, format="json").json()[
        "id"
    ]
    second_id = api_client.post("/api/v1/organisations", {"name": "Second"}, format="json").json()[
        "id"
    ]

    switched = api_client.post(
        "/api/v1/me/switch-organisation",
        {"organisation_id": second_id},
        format="json",
    )
    assert switched.status_code == 200
    assert switched.json()["id"] == second_id
    assert api_client.session.get("active_org_id") == second_id
    assert first_id != second_id


def test_role_assignment_escalation_is_rejected(api_client, make_user):
    owner = _verified_client(api_client, make_user, "root@example.test")
    org_id = api_client.post("/api/v1/organisations", {"name": "Esc Org"}, format="json").json()[
        "id"
    ]
    api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "climber@example.test"},
        format="json",
    )
    token = extract_token_from_outbox(0)
    climber = make_user(email="climber@example.test", verified=True)
    api_client.force_authenticate(user=climber)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201
    membership_id = accepted.json()["id"]

    # Even knowing the Administrator role id (fetched by the owner), the
    # General Member climber cannot self-promote: no member.assign_role.
    api_client.force_authenticate(user=owner)
    roles = api_client.get(f"/api/v1/organisations/{org_id}/roles").json()
    admin_role = next(r for r in roles if r["system_key"] == "administrator")

    api_client.force_authenticate(user=climber)
    # Role listing is also denied (requires role.manage/member.assign_role).
    assert api_client.get(f"/api/v1/organisations/{org_id}/roles").status_code == 403
    attempt = api_client.post(
        f"/api/v1/organisations/{org_id}/members/{membership_id}/roles",
        {"role_id": admin_role["id"]},
        format="json",
    )
    assert attempt.status_code == 403
    # And climber's own roles are unchanged.
    mine = api_client.get("/api/v1/me/organisations").json()
    assert mine[0]["roles"] == ["General Member"]


def test_owner_can_assign_and_remove_role(api_client, make_user):
    """Regression: role assignment/removal audit calls used an
    ``organisation_id`` kwarg that ``record_audit`` did not accept,
    returning HTTP 500 on the success path."""
    owner = _verified_client(api_client, make_user, "assigner@example.test")
    org_id = api_client.post("/api/v1/organisations", {"name": "Assign Org"}, format="json").json()[
        "id"
    ]
    api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "assignee@example.test"},
        format="json",
    )
    token = extract_token_from_outbox(0)
    assignee = make_user(email="assignee@example.test", verified=True)
    api_client.force_authenticate(user=assignee)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201
    membership_id = accepted.json()["id"]

    api_client.force_authenticate(user=owner)
    roles = api_client.get(f"/api/v1/organisations/{org_id}/roles").json()
    manager_role = next(r for r in roles if r["system_key"] == "manager")

    assigned = api_client.post(
        f"/api/v1/organisations/{org_id}/members/{membership_id}/roles",
        {"role_id": manager_role["id"]},
        format="json",
    )
    assert assigned.status_code == 204

    api_client.force_authenticate(user=assignee)
    mine = api_client.get("/api/v1/me/organisations").json()
    org_entry = next(entry for entry in mine if entry["id"] == org_id)
    assert "Manager" in org_entry["roles"]

    api_client.force_authenticate(user=owner)
    removed = api_client.delete(
        f"/api/v1/organisations/{org_id}/members/{membership_id}/roles/{manager_role['id']}"
    )
    assert removed.status_code == 204

    api_client.force_authenticate(user=assignee)
    mine = api_client.get("/api/v1/me/organisations").json()
    org_entry = next(entry for entry in mine if entry["id"] == org_id)
    assert org_entry["roles"] == ["General Member"]


def test_openapi_schema_served_under_v1(api_client):
    response = api_client.get("/api/v1/schema/?format=json")
    assert response.status_code == 200
    paths = response.json().get("paths", {})
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/organisations" in paths
    assert re.search(r"api/v1", api_client.get("/api/v1/docs/").content.decode(), re.I)


def test_invited_registration_requires_verified_email_before_membership(api_client, make_user):
    _verified_client(api_client, make_user, "phase5-owner@example.test")
    org_id = api_client.post(
        "/api/v1/organisations", {"name": "Phase Five Invite"}, format="json"
    ).json()["id"]
    invite = api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "phase5-new-user@example.test"},
        format="json",
    )
    assert invite.status_code == 201
    invitation_token = extract_token_from_outbox(0)

    api_client.force_authenticate(user=None)
    registered = api_client.post(
        "/api/v1/auth/register",
        {
            "email": "phase5-new-user@example.test",
            "password": "AgriFlow-Test-42!",
            "full_name": "Phase Five Invitee",
            "invitation_token": invitation_token,
        },
        format="json",
    )
    assert registered.status_code == 201
    assert registered.json()["invitation_pending"] is True
    verification_token = extract_token_from_outbox(1)

    from identity.models import User

    invitee = User.objects.get(email="phase5-new-user@example.test")
    api_client.force_authenticate(user=invitee)
    denied = api_client.post(
        "/api/v1/invitations/accept", {"token": invitation_token}, format="json"
    )
    assert denied.status_code == 403

    api_client.force_authenticate(user=None)
    verified = api_client.post(
        "/api/v1/auth/verify-email", {"token": verification_token}, format="json"
    )
    assert verified.status_code == 200
    invitee.refresh_from_db()
    api_client.force_authenticate(user=invitee)
    accepted = api_client.post(
        "/api/v1/invitations/accept", {"token": invitation_token}, format="json"
    )
    assert accepted.status_code == 201
    assert accepted.json()["organisation_id"] == org_id


def test_public_invitation_inspection_and_management(api_client, make_user):
    owner = _verified_client(api_client, make_user, "phase5-admin@example.test")
    org_id = api_client.post(
        "/api/v1/organisations", {"name": "Invitation Management"}, format="json"
    ).json()["id"]
    created = api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "review-invite@example.test"},
        format="json",
    )
    assert created.status_code == 201
    token = extract_token_from_outbox(0)

    api_client.force_authenticate(user=None)
    inspected = api_client.post(
        "/api/v1/invitations/inspect",
        {"email": "review-invite@example.test", "token": token},
        format="json",
    )
    assert inspected.status_code == 200
    assert inspected.json()["organisation"]["name"] == "Invitation Management"

    api_client.force_authenticate(user=owner)
    listed = api_client.get(f"/api/v1/organisations/{org_id}/invitations/list")
    assert listed.status_code == 200
    assert listed.json()[0]["email"] == "review-invite@example.test"
    revoked = api_client.post(
        f"/api/v1/organisations/{org_id}/invitations/{created.json()['id']}/revoke",
        format="json",
    )
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"

    api_client.force_authenticate(user=make_user(email="phase5-admin2@example.test"))
    # The second user is not an organisation member and cannot manage invitations.
    assert api_client.get(f"/api/v1/organisations/{org_id}/invitations/list").status_code == 403


def test_organisation_email_domain_challenge_is_dns_only(api_client, make_user):
    _verified_client(api_client, make_user, "domain-owner@example.test")
    org_id = api_client.post(
        "/api/v1/organisations", {"name": "Domain Owner"}, format="json"
    ).json()["id"]
    response = api_client.post(
        f"/api/v1/organisations/{org_id}/email-domains",
        {"domain": "Example.ORG"},
        format="json",
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["domain"] == "example.org"
    assert payload["record_type"] == "TXT"
    assert payload["record_name"] == "_agriflow-verification.example.org"
    assert payload["record_value"].startswith("agriflow-verification=")
    domains = api_client.get(f"/api/v1/organisations/{org_id}/email-domains")
    assert domains.status_code == 200
    assert domains.json()[0]["verified"] is False
    domain_row = EmailDomain.objects.get(domain="example.org")
    assert domain_row.verified_by is None

    class TxtAnswer:
        strings = [payload["record_value"].encode("utf-8")]

    with patch("dns.resolver.resolve", return_value=[TxtAnswer()]):
        verified = api_client.post(
            f"/api/v1/organisations/{org_id}/email-domains/{payload['id']}/verify",
            format="json",
        )
    assert verified.status_code == 200
    domain_row.refresh_from_db()
    assert domain_row.verified_at is not None
    assert domain_row.verified_by_id is not None
    assert domain_row.challenge_token_hash == ""
    assert domain_row.challenge_expires_at is None

    invalid = api_client.post(
        f"/api/v1/organisations/{org_id}/email-domains",
        {"domain": "invalid-example.net"},
        format="json",
    )
    assert invalid.status_code == 201
    invalid_payload = invalid.json()

    class InvalidTxtAnswer:
        strings = [b"agriflow-verification=wrong-token"]

    with patch("dns.resolver.resolve", return_value=[InvalidTxtAnswer()]):
        rejected = api_client.post(
            f"/api/v1/organisations/{org_id}/email-domains/{invalid_payload['id']}/verify",
            format="json",
        )
    assert rejected.status_code == 400
    assert EmailDomain.objects.get(domain="invalid-example.net").verified_at is None
