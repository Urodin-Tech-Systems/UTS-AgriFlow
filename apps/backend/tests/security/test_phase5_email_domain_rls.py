"""Phase 5 PostgreSQL tenant-isolation coverage for organisation email domains."""

import os
import uuid

import pytest
from django.db import connection

from core.tenancy import tenant_context, user_context
from organizations import services
from organizations.models import EmailDomain

RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"

pytestmark = pytest.mark.django_db


def _require_postgres():
    if connection.vendor != "postgresql":
        if RUN_RLS:
            pytest.fail("Phase 5 RLS tests must run against PostgreSQL when RUN_RLS_TESTS=1")
        pytest.skip("Email-domain RLS tests require PostgreSQL (set RUN_RLS_TESTS=1)")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        current = cursor.fetchone()[0]
    assert current == "agriflow_app", f"RLS tests must run as agriflow_app, got {current}"


def test_email_domain_rows_are_isolated_by_organisation(make_user):
    _require_postgres()
    owner = make_user(email="phase5-domain-owner@example.test", verified=True)
    outsider = make_user(email="phase5-domain-outsider@example.test", verified=True)
    organisation_id = uuid.UUID(services.create_organisation(owner, "Phase Five Domain RLS")["id"])

    with tenant_context(organisation_id, owner.pk, owner.email):
        EmailDomain.objects.create(
            organisation_id=organisation_id,
            domain="phase5-domain-isolation.example.test",
            verified_by=owner,
        )
        assert (
            EmailDomain.objects.filter(domain="phase5-domain-isolation.example.test").count() == 1
        )

    with user_context(outsider.pk, outsider.email):
        assert (
            EmailDomain.objects.filter(domain="phase5-domain-isolation.example.test").count() == 0
        )

    with tenant_context(uuid.uuid4(), outsider.pk, outsider.email):
        assert (
            EmailDomain.objects.filter(domain="phase5-domain-isolation.example.test").count() == 0
        )

    with tenant_context(organisation_id, owner.pk, owner.email):
        assert (
            EmailDomain.objects.filter(domain="phase5-domain-isolation.example.test").count() == 1
        )
