"""PostgreSQL Row-Level Security tests (Phase 1 PR-A).

Authoritative only against PostgreSQL. When ``RUN_RLS_TESTS=1`` (CI and the
local PostgreSQL run) these tests FAIL on any other backend or when the
runtime role can bypass RLS. Locally on SQLite they skip unless forced.
"""

import os
import uuid

import pytest
from django.db import DatabaseError, connection, transaction

from core.tenancy import tenant_context, user_context
from organizations import services
from organizations.models import Membership, Organisation

RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"

pytestmark = pytest.mark.django_db(transaction=True)


def _require_postgres():
    if connection.vendor != "postgresql":
        if RUN_RLS:
            pytest.fail("RLS tests must run against PostgreSQL when RUN_RLS_TESTS=1")
        pytest.skip("RLS tests require PostgreSQL (set RUN_RLS_TESTS=1 on PostgreSQL)")


def _assert_runtime_role_subject():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_user, "
            "(SELECT rolbypassrls FROM pg_roles WHERE rolname = current_user), "
            "(SELECT rolsuper FROM pg_roles WHERE rolname = current_user)"
        )
        current_user, bypass, superuser = cursor.fetchone()
    assert bypass is False, f"role {current_user} must have BYPASSRLS disabled"
    assert superuser is False, f"role {current_user} must not be a superuser"
    return current_user


@pytest.fixture
def two_orgs(make_user):
    _require_postgres()
    current_user = _assert_runtime_role_subject()
    assert current_user == "agriflow_app", f"RLS tests must run as agriflow_app, got {current_user}"
    user_a = make_user(email="alpha@example.test", verified=True)
    user_b = make_user(email="beta@example.test", verified=True)
    org_a = services.create_organisation(user_a, "Alpha")
    org_b = services.create_organisation(user_b, "Beta")
    return {
        "user_a": user_a,
        "user_b": user_b,
        "org_a": uuid.UUID(org_a["id"]),
        "org_b": uuid.UUID(org_b["id"]),
    }


def test_cross_tenant_read_isolation_orm_and_raw_sql(two_orgs):
    with tenant_context(two_orgs["org_a"], two_orgs["user_a"].pk, two_orgs["user_a"].email):
        names = list(Organisation.objects.values_list("name", flat=True))
        assert names == ["Alpha"]
        with connection.cursor() as cursor:
            cursor.execute("SELECT name FROM organizations_organisation ORDER BY name")
            raw_names = [row[0] for row in cursor.fetchall()]
        assert raw_names == ["Alpha"]
        assert not Membership.objects.filter(organisation_id=two_orgs["org_b"]).exists()


def test_missing_context_denies_reads_and_writes(two_orgs):
    # No set_config: default empty context in a fresh transaction.
    with transaction.atomic():
        assert Organisation.objects.count() == 0
        assert Membership.objects.count() == 0
        with pytest.raises(DatabaseError), transaction.atomic():
            Organisation.objects.create(name="Sneaky", created_by=two_orgs["user_a"])
        transaction.set_rollback(True)


def test_cross_tenant_insert_update_delete_rejected(two_orgs):
    user_a, org_b = two_orgs["user_a"], two_orgs["org_b"]
    with tenant_context(two_orgs["org_a"], user_a.pk, user_a.email):
        # INSERT into the other tenant is rejected by WITH CHECK.
        with pytest.raises(DatabaseError), transaction.atomic():
            Organisation.objects.create(id=org_b, name="Beta Clone")
        # UPDATE/DELETE affect zero rows for the other tenant.
        updated = Organisation.objects.filter(pk=org_b).update(name="Hijacked")
        assert updated == 0
        deleted = Organisation.objects.filter(pk=org_b).delete()
        assert deleted[0] == 0
        assert Membership.objects.filter(organisation_id=org_b).delete()[0] == 0


def test_user_context_sees_only_own_memberships(two_orgs):
    with user_context(two_orgs["user_a"].pk, two_orgs["user_a"].email):
        org_ids = set(Membership.objects.values_list("organisation_id", flat=True))
        assert org_ids == {two_orgs["org_a"]}
        # Organisation-wide tables (roles) deny access without org context.
        from organizations.models import Role

        assert Role.objects.count() == 0


def test_connection_reuse_does_not_leak_tenant_context(two_orgs):
    with tenant_context(two_orgs["org_a"], two_orgs["user_a"].pk, two_orgs["user_a"].email):
        assert Organisation.objects.count() == 1
    # Same pooled connection, new transaction, no context: must deny.
    with transaction.atomic():
        assert Organisation.objects.count() == 0
        transaction.set_rollback(True)
    with tenant_context(two_orgs["org_b"], two_orgs["user_b"].pk, two_orgs["user_b"].email):
        names = list(Organisation.objects.values_list("name", flat=True))
        assert names == ["Beta"]
    with transaction.atomic():
        assert Organisation.objects.count() == 0
        transaction.set_rollback(True)


def test_audit_events_are_append_only_for_runtime_role(two_orgs):
    from core.models import AuditEvent

    with tenant_context(two_orgs["org_a"], two_orgs["user_a"].pk, two_orgs["user_a"].email):
        assert AuditEvent.objects.filter(organisation_id=two_orgs["org_a"]).exists()
        with pytest.raises(DatabaseError), transaction.atomic():
            AuditEvent.objects.filter(organisation_id=two_orgs["org_a"]).update(action="x")
        transaction.set_rollback(True)


def test_rls_is_enabled_and_forced(two_orgs):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT relname, relrowsecurity, relforcerowsecurity "
            "FROM pg_class WHERE relname IN "
            "('organizations_organisation','organizations_membership',"
            "'organizations_role','organizations_invitation','core_auditevent') "
            "ORDER BY relname"
        )
        rows = cursor.fetchall()
    assert len(rows) == 5
    for relname, enabled, forced in rows:
        assert enabled and forced, f"{relname}: ENABLE+FORCE RLS required"
