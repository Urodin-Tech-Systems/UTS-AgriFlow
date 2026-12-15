"""Phase 2 PostgreSQL RLS tests: tenant tables + global catalogue.

Authoritative only against PostgreSQL as ``agriflow_app`` with
RUN_RLS_TESTS=1 (same contract as test_rls.py).
"""

import os
import uuid

import pytest
from django.db import DatabaseError, connection, transaction

from core.tenancy import tenant_context, user_context
from organizations import services
from suppliers.models import Producer, ProductionRecord

RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"

pytestmark = pytest.mark.django_db(transaction=True)


def _require_postgres():
    if connection.vendor != "postgresql":
        if RUN_RLS:
            pytest.fail("RLS tests must run against PostgreSQL when RUN_RLS_TESTS=1")
        pytest.skip("RLS tests require PostgreSQL (set RUN_RLS_TESTS=1 on PostgreSQL)")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        current = cursor.fetchone()[0]
    assert current == "agriflow_app", f"RLS tests must run as agriflow_app, got {current}"


@pytest.fixture
def two_orgs(make_user):
    _require_postgres()
    user_a = make_user(email="p2a@example.test", verified=True)
    user_b = make_user(email="p2b@example.test", verified=True)
    org_a = uuid.UUID(services.create_organisation(user_a, "P2 Alpha")["id"])
    org_b = uuid.UUID(services.create_organisation(user_b, "P2 Beta")["id"])
    return {"user_a": user_a, "user_b": user_b, "org_a": org_a, "org_b": org_b}


def _make_producer(ctx):
    with tenant_context(ctx["org_a"], ctx["user_a"].pk, ctx["user_a"].email):
        return Producer.objects.create(organisation_id=ctx["org_a"], display_name="Tenant A Farmer")


def test_catalogue_readable_but_not_writable_by_app_role(two_orgs):
    # NOTE: this test must stay first in this file. transaction=True
    # teardowns flush every table (including the migrated catalogue seed),
    # and the runtime role cannot reseed under the SELECT-only RLS policy.
    with tenant_context(two_orgs["org_a"], two_orgs["user_a"].pk, two_orgs["user_a"].email):
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM commodities_commodity")
            assert cursor.fetchone()[0] >= 10
            cursor.execute("SELECT count(*) FROM commodities_measurementunit")
            assert cursor.fetchone()[0] >= 5
    # Writes to the global catalogue are revoked for the runtime role.
    with tenant_context(two_orgs["org_a"], two_orgs["user_a"].pk, two_orgs["user_a"].email):
        with pytest.raises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO commodities_commoditycategory "
                    "(id, name, slug, description, sort_order, is_active, created_at, updated_at) "
                    "VALUES (%s, 'Hack', 'hack', '', 99, true, now(), now())",
                    [str(uuid.uuid4())],
                )
        transaction.set_rollback(True)


def test_producer_cross_tenant_isolation(two_orgs):
    producer = _make_producer(two_orgs)
    with tenant_context(two_orgs["org_b"], two_orgs["user_b"].pk, two_orgs["user_b"].email):
        assert Producer.objects.count() == 0
        assert not Producer.objects.filter(pk=producer.pk).exists()
        assert Producer.objects.filter(pk=producer.pk).update(display_name="Hijacked") == 0
        assert Producer.objects.filter(pk=producer.pk).delete()[0] == 0
        with pytest.raises(DatabaseError), transaction.atomic():
            Producer.objects.create(organisation_id=two_orgs["org_a"], display_name="Sneaky")
        transaction.set_rollback(True)


def test_producer_missing_context_denies(two_orgs):
    _make_producer(two_orgs)
    with transaction.atomic():
        assert Producer.objects.count() == 0
        assert ProductionRecord.objects.count() == 0
        with pytest.raises(DatabaseError), transaction.atomic():
            Producer.objects.create(display_name="No Context")
        transaction.set_rollback(True)
    with user_context(two_orgs["user_a"].pk, two_orgs["user_a"].email):
        assert Producer.objects.count() == 0


def test_phase2_tables_force_rls(two_orgs):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname IN "
            "('suppliers_producer','suppliers_producercommodity','suppliers_productionlocation',"
            "'suppliers_productionrecord','commodities_commodity','commodities_commoditycategory') "
            "ORDER BY relname"
        )
        rows = cursor.fetchall()
    assert len(rows) == 6
    for relname, enabled, forced in rows:
        assert enabled and forced, f"{relname}: ENABLE+FORCE RLS required"
