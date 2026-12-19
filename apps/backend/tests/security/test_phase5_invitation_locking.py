"""Phase 5 invitation single-use locking regression (PostgreSQL only)."""

import os

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.exceptions import ValidationError

from core.tenancy import tenant_context
from organizations import services
from organizations.models import Invitation, Organisation

pytestmark = pytest.mark.django_db
RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"


def test_invitation_acceptance_locks_single_use_capability(make_user):
    if connection.vendor != "postgresql":
        if RUN_RLS:
            pytest.fail("Invitation locking test must run on PostgreSQL when RUN_RLS_TESTS=1")
        pytest.skip("Invitation row-lock verification requires PostgreSQL")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        assert cursor.fetchone()[0] == "agriflow_app"

    owner = make_user(email="phase5-lock-owner@example.test", verified=True)
    invitee = make_user(email="phase5-lock-invitee@example.test", verified=True)
    organisation_id = services.create_organisation(owner, "Invitation Lock Test")["id"]

    with tenant_context(organisation_id, owner.pk, owner.email):
        organisation = Organisation.objects.get(pk=organisation_id)
        invitation, raw_token = Invitation.create_for_org(
            organisation, invitee.email, owner
        )

    with CaptureQueriesContext(connection) as queries:
        accepted = services.accept_invitation(invitee, raw_token)

    assert accepted["organisation_id"] == str(organisation_id)
    assert any(
        "FOR UPDATE" in query["sql"].upper()
        and Invitation._meta.db_table in query["sql"]
        for query in queries.captured_queries
    ), "acceptance must lock the invitation row before consuming its single-use token"

    with pytest.raises(ValidationError, match="Invalid or expired invitation"):
        services.accept_invitation(invitee, raw_token)
