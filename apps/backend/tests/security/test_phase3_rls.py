"""Phase 3 PostgreSQL RLS tests for procurement/aggregation tables.

Authoritative only against PostgreSQL as ``agriflow_app`` with
RUN_RLS_TESTS=1. Uses plain ``django_db`` (rollback) so the migrated
catalogue seed survives between tests.
"""

import os
import uuid

import pytest
from django.db import DatabaseError, connection, transaction

from aggregation.models import AggregationBatch, CollectionRecord
from commodities.models import Commodity, MeasurementUnit
from core.tenancy import tenant_context, user_context
from organizations import services
from procurement.models import (
    DeliveryRecord,
    ProcurementRequirement,
    RequirementLine,
    SourcingRecord,
)
from suppliers.models import Producer

RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"

pytestmark = pytest.mark.django_db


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
    user_a = make_user(email="p3a@example.test", verified=True)
    user_b = make_user(email="p3b@example.test", verified=True)
    org_a = uuid.UUID(services.create_organisation(user_a, "P3 Alpha")["id"])
    org_b = uuid.UUID(services.create_organisation(user_b, "P3 Beta")["id"])
    return {"user_a": user_a, "user_b": user_b, "org_a": org_a, "org_b": org_b}


def _seed_org_a(ctx):
    maize = Commodity.objects.get(code="MAIZE")
    kg = MeasurementUnit.objects.get(code="kg")
    with tenant_context(ctx["org_a"], ctx["user_a"].pk, ctx["user_a"].email):
        producer = Producer.objects.create(organisation_id=ctx["org_a"], display_name="RLS Farmer")
        req = ProcurementRequirement.objects.create(
            organisation_id=ctx["org_a"], reference="REQ-RLS-1", title="RLS Requirement"
        )
        line = RequirementLine.objects.create(
            organisation_id=ctx["org_a"],
            requirement=req,
            commodity=maize,
            quantity_required=100,
            unit=kg,
        )
        batch = AggregationBatch.objects.create(
            organisation_id=ctx["org_a"],
            reference="AGG-RLS-1",
            title="RLS Batch",
            commodity=maize,
            unit=kg,
        )
        return producer, req, line, batch


def test_phase3_cross_tenant_isolation(two_orgs):
    producer, req, line, batch = _seed_org_a(two_orgs)
    with tenant_context(two_orgs["org_b"], two_orgs["user_b"].pk, two_orgs["user_b"].email):
        assert ProcurementRequirement.objects.count() == 0
        assert RequirementLine.objects.count() == 0
        assert SourcingRecord.objects.count() == 0
        assert DeliveryRecord.objects.count() == 0
        assert AggregationBatch.objects.count() == 0
        assert CollectionRecord.objects.count() == 0
        assert not ProcurementRequirement.objects.filter(pk=req.pk).exists()
        assert ProcurementRequirement.objects.filter(pk=req.pk).update(title="Hijacked") == 0
        assert ProcurementRequirement.objects.filter(pk=req.pk).delete()[0] == 0
        assert AggregationBatch.objects.filter(pk=batch.pk).update(title="Hijacked") == 0
        with pytest.raises(DatabaseError), transaction.atomic():
            ProcurementRequirement.objects.create(
                organisation_id=two_orgs["org_a"], reference="REQ-X", title="Sneaky"
            )
        transaction.set_rollback(True)
        with pytest.raises(DatabaseError), transaction.atomic():
            SourcingRecord.objects.create(
                organisation_id=two_orgs["org_a"],
                requirement_line=line,
                producer=producer,
                quantity=1,
                unit_id=line.unit_id,
                sourced_date="2026-12-20",
            )
        transaction.set_rollback(True)


def test_phase3_missing_context_denies(two_orgs):
    _seed_org_a(two_orgs)
    with transaction.atomic():
        # Plain django_db wraps the test in one rollback transaction, so the
        # transaction-local tenant setting from seeding is still visible.
        # Clear it explicitly to establish the missing-context condition
        # (in production each request transaction ends and the setting dies).
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('app.current_org', '', true), "
                "set_config('app.current_user', '', true), "
                "set_config('app.current_email', '', true)"
            )
        assert ProcurementRequirement.objects.count() == 0
        assert RequirementLine.objects.count() == 0
        assert AggregationBatch.objects.count() == 0
        assert CollectionRecord.objects.count() == 0
        with pytest.raises(DatabaseError), transaction.atomic():
            ProcurementRequirement.objects.create(reference="REQ-NC", title="No Context")
        transaction.set_rollback(True)
    with user_context(two_orgs["user_a"].pk, two_orgs["user_a"].email):
        assert ProcurementRequirement.objects.count() == 0
        assert AggregationBatch.objects.count() == 0


def test_phase3_tables_force_rls(two_orgs):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname IN "
            "('procurement_procurementrequirement','procurement_requirementline',"
            "'procurement_sourcingrecord','procurement_deliveryrecord',"
            "'aggregation_aggregationbatch','aggregation_collectionrecord') "
            "ORDER BY relname"
        )
        rows = cursor.fetchall()
    assert len(rows) == 6
    for relname, enabled, forced in rows:
        assert enabled and forced, f"{relname}: ENABLE+FORCE RLS required"
