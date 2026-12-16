"""Phase 4 PostgreSQL RLS tests for warehousing tables.

Authoritative only against PostgreSQL as ``agriflow_app`` with
RUN_RLS_TESTS=1. Uses plain ``django_db`` (rollback) so the migrated
catalogue seed survives between tests.
"""

import os
import uuid
from decimal import Decimal

import pytest
from django.db import DatabaseError, connection, transaction

from aggregation.models import AggregationBatch, BatchStatus, CollectionOutcome, CollectionRecord
from commodities.models import Commodity, MeasurementUnit
from core.tenancy import tenant_context
from organizations import services
from suppliers.models import Producer, ProducerCommodity
from warehousing import services as wh
from warehousing.models import (
    InventoryMovement,
    StockAdjustment,
    StockCount,
    StockCountLine,
    StockIssue,
    StockLot,
    StockReceipt,
    StockTransfer,
    StorageLocation,
    Warehouse,
)

RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"

pytestmark = pytest.mark.django_db

DATE = "2026-12-20"
TABLES = [
    "warehousing_warehouse",
    "warehousing_storagelocation",
    "warehousing_stockreceipt",
    "warehousing_stocklot",
    "warehousing_inventorymovement",
    "warehousing_stocktransfer",
    "warehousing_stockissue",
    "warehousing_stockadjustment",
    "warehousing_stockcount",
    "warehousing_stockcountline",
]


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
    user_a = make_user(email="p4a@example.test", verified=True)
    user_b = make_user(email="p4b@example.test", verified=True)
    org_a = uuid.UUID(services.create_organisation(user_a, "P4 Alpha")["id"])
    org_b = uuid.UUID(services.create_organisation(user_b, "P4 Beta")["id"])
    return {"user_a": user_a, "user_b": user_b, "org_a": org_a, "org_b": org_b}


@pytest.fixture
def seeded(two_orgs):
    ctx = two_orgs
    user, org = ctx["user_a"], ctx["org_a"]
    maize = Commodity.objects.get(code="MAIZE")
    kg = MeasurementUnit.objects.get(code="kg")
    with tenant_context(org, user.pk, user.email):
        producer = Producer.objects.create(organisation_id=org, display_name="RLS Farmer")
        ProducerCommodity.objects.create(organisation_id=org, producer=producer, commodity=maize)
        batch = AggregationBatch.objects.create(
            organisation_id=org,
            reference="AGG-P4RLS",
            title="RLS Batch",
            commodity=maize,
            unit=kg,
            status=BatchStatus.OPEN,
        )
        collection = CollectionRecord.objects.create(
            organisation_id=org,
            batch=batch,
            producer=producer,
            commodity=maize,
            quantity=Decimal("100"),
            unit=kg,
            collection_date="2026-12-19",
            outcome=CollectionOutcome.ACCEPTED,
        )
    warehouse = wh.create_warehouse(user, org, {"code": "WHRLS", "name": "RLS Depot"})
    loc_a = wh.create_location(user, org, warehouse["id"], {"code": "RLSA", "name": "Bay A"})
    loc_b = wh.create_location(user, org, warehouse["id"], {"code": "RLSB", "name": "Bay B"})
    receipt = wh.create_receipt(
        user,
        org,
        {
            "source_collection_id": collection.pk,
            "location_id": loc_a["id"],
            "quantity": "100",
            "receipt_date": DATE,
        },
    )
    lot_id = receipt["lot_id"]
    wh.create_transfer(
        user,
        org,
        {
            "lot_id": lot_id,
            "from_location_id": loc_a["id"],
            "to_location_id": loc_b["id"],
            "quantity": "10",
            "operation_date": DATE,
        },
    )
    wh.create_issue(
        user,
        org,
        {"lot_id": lot_id, "location_id": loc_a["id"], "quantity": "5", "operation_date": DATE},
    )
    wh.create_adjustment(
        user,
        org,
        {
            "lot_id": lot_id,
            "location_id": loc_a["id"],
            "quantity": "2",
            "direction": "out",
            "reason_code": "damage",
            "operation_date": DATE,
        },
    )
    count = wh.create_count(user, org, {"location_id": loc_b["id"]})
    return {
        **ctx,
        "warehouse_id": warehouse["id"],
        "loc_a": loc_a["id"],
        "loc_b": loc_b["id"],
        "lot_id": lot_id,
        "count_id": count["id"],
    }


MODELS = [
    Warehouse,
    StorageLocation,
    StockReceipt,
    StockLot,
    InventoryMovement,
    StockTransfer,
    StockIssue,
    StockAdjustment,
    StockCount,
    StockCountLine,
]


def test_phase4_cross_tenant_isolation(seeded):
    with tenant_context(seeded["org_b"], seeded["user_b"].pk, seeded["user_b"].email):
        for model in MODELS:
            assert model.objects.count() == 0, model.__name__
        assert not Warehouse.objects.filter(pk=seeded["warehouse_id"]).exists()
        assert Warehouse.objects.filter(pk=seeded["warehouse_id"]).update(name="Hijacked") == 0
        assert Warehouse.objects.filter(pk=seeded["warehouse_id"]).delete()[0] == 0
        # Movement ledger: UPDATE/DELETE are revoked from agriflow_app, so
        # even a same-tenant update/delete is a hard privilege denial.
        with pytest.raises(DatabaseError), transaction.atomic():
            InventoryMovement.objects.filter(lot_id=seeded["lot_id"]).update(quantity=999)
        transaction.set_rollback(True)
        with pytest.raises(DatabaseError), transaction.atomic():
            InventoryMovement.objects.filter(lot_id=seeded["lot_id"]).delete()
        transaction.set_rollback(True)
        with pytest.raises(DatabaseError), transaction.atomic():
            Warehouse.objects.create(organisation_id=seeded["org_a"], code="SNEAKY", name="Sneaky")
        transaction.set_rollback(True)


def test_phase4_missing_context_denies(seeded):
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('app.current_org', '', true), "
                "set_config('app.current_user', '', true), "
                "set_config('app.current_email', '', true)"
            )
        for model in MODELS:
            assert model.objects.count() == 0, model.__name__
        with pytest.raises(DatabaseError), transaction.atomic():
            Warehouse.objects.create(code="NCWH", name="No Context")
        transaction.set_rollback(True)


def test_phase4_tables_enable_and_force_rls(seeded):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class "
            "WHERE relname = ANY(%s) ORDER BY relname",
            [TABLES],
        )
        rows = {name: (enabled, forced) for name, enabled, forced in cursor.fetchall()}
    assert set(rows) == set(TABLES)
    for table, (enabled, forced) in rows.items():
        assert enabled and forced, table


def test_phase4_movement_ledger_grants_revoked(seeded):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT privilege_type FROM information_schema.role_table_grants "
            "WHERE table_name = 'warehousing_inventorymovement' AND grantee = 'agriflow_app'"
        )
        privileges = {row[0] for row in cursor.fetchall()}
    assert "INSERT" in privileges
    assert "SELECT" in privileges
    assert "UPDATE" not in privileges
    assert "DELETE" not in privileges
    # And functionally: the runtime role cannot rewrite the ledger.
    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        with pytest.raises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE warehousing_inventorymovement SET quantity = 0 WHERE lot_id = %s",
                    [seeded["lot_id"]],
                )
        transaction.set_rollback(True)


def test_phase4_stocklot_grants_revoked(seeded):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT privilege_type FROM information_schema.role_table_grants "
            "WHERE table_name = 'warehousing_stocklot' AND grantee = 'agriflow_app'"
        )
        privileges = {row[0] for row in cursor.fetchall()}
    assert "INSERT" in privileges
    assert "SELECT" in privileges
    assert "UPDATE" not in privileges
    assert "DELETE" not in privileges
    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        with pytest.raises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE warehousing_stocklot SET received_date = %s WHERE id = %s",
                    [DATE, seeded["lot_id"]],
                )
        transaction.set_rollback(True)
        with pytest.raises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE warehousing_stocklot SET updated_at = NOW() WHERE id = %s",
                    [seeded["lot_id"]],
                )
        transaction.set_rollback(True)
        with pytest.raises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM warehousing_stocklot WHERE id = %s", [seeded["lot_id"]])
        transaction.set_rollback(True)
