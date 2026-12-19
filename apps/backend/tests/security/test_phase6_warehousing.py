"""Phase 6 security and ledger verification for warehousing.

These tests require PostgreSQL with RUN_RLS_TESTS=1 and the agriflow_app
runtime role. They exercise service-level permission checks and database
immutability rather than only inspecting role configuration.
"""

import os
import uuid
from decimal import Decimal

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.models import Sum
from rest_framework.exceptions import PermissionDenied

from aggregation.models import AggregationBatch, BatchStatus, CollectionOutcome, CollectionRecord
from commodities.models import Commodity, MeasurementUnit
from core.tenancy import tenant_context
from organizations import services as org_services
from organizations.models import Membership, MembershipRole, Role
from organizations.permissions import SYSTEM_ROLES
from suppliers.models import Producer
from warehousing import services as wh
from warehousing.models import InventoryMovement, StockLot

pytestmark = pytest.mark.django_db
RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"
DATE = "2026-12-20"


def _require_postgres():
    if connection.vendor != "postgresql":
        if RUN_RLS:
            pytest.fail("Phase 6 tests must run on PostgreSQL when RUN_RLS_TESTS=1")
        pytest.skip("Phase 6 tests require PostgreSQL (set RUN_RLS_TESTS=1)")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        current = cursor.fetchone()[0]
    assert current == "agriflow_app", f"Expected agriflow_app runtime role, got {current}"


@pytest.fixture
def two_orgs(make_user):
    _require_postgres()
    user_a = make_user(email="p6-owner-a@example.test", verified=True)
    user_b = make_user(email="p6-owner-b@example.test", verified=True)
    org_a = uuid.UUID(org_services.create_organisation(user_a, "Phase 6 Alpha")["id"])
    org_b = uuid.UUID(org_services.create_organisation(user_b, "Phase 6 Beta")["id"])
    return {"user_a": user_a, "user_b": user_b, "org_a": org_a, "org_b": org_b}


@pytest.fixture
def seeded(two_orgs):
    user, org = two_orgs["user_a"], two_orgs["org_a"]
    maize = Commodity.objects.get(code="MAIZE")
    kg = MeasurementUnit.objects.get(code="kg")

    with tenant_context(org, user.pk, user.email):
        producer = Producer.objects.create(
            organisation_id=org, display_name="Phase 6 Test Producer"
        )
        batch = AggregationBatch.objects.create(
            organisation_id=org,
            reference="AGG-P6-SECURITY",
            title="Phase 6 security batch",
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
            collection_date=DATE,
            outcome=CollectionOutcome.ACCEPTED,
        )

    warehouse = wh.create_warehouse(user, org, {"code": "P6-WH", "name": "Phase 6 Warehouse"})
    location = wh.create_location(
        user, org, warehouse["id"], {"code": "P6-LOC", "name": "Phase 6 Location"}
    )
    receipt = wh.create_receipt(
        user,
        org,
        {
            "source_collection_id": collection.pk,
            "location_id": location["id"],
            "quantity": "100",
            "receipt_date": DATE,
        },
    )
    return {
        **two_orgs,
        "warehouse_id": warehouse["id"],
        "location_id": location["id"],
        "lot_id": receipt["lot_id"],
        "receipt_id": receipt["id"],
    }


def _add_warehouse_officer(seeded, make_user):
    user = make_user(email="p6-warehouse-officer@example.test", verified=True)
    org = seeded["org_a"]
    with tenant_context(org, seeded["user_a"].pk, seeded["user_a"].email):
        membership = Membership.objects.create(organisation_id=org, user=user)
        role = Role.objects.get(organisation_id=org, system_key="warehouse_officer")
        MembershipRole.objects.create(
            organisation_id=org, membership=membership, role=role
        )
    return user


def test_warehouse_officer_rbac(seeded):
    _require_postgres()
    expected = {
        "catalogue.view",
        "aggregation.view",
        "inventory.view",
        "inventory.manage",
        "warehouse.view",
    }
    display_name, permissions = SYSTEM_ROLES["warehouse_officer"]
    assert display_name == "Warehouse Officer"
    assert set(permissions) == expected

    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        role = Role.objects.get(organisation_id=seeded["org_a"], system_key="warehouse_officer")
        actual = set(role.permissions.values_list("permission", flat=True))
    assert actual == expected


def test_warehouse_officer_can_handle_stock_but_not_adjust(seeded, make_user):
    _require_postgres()
    officer = _add_warehouse_officer(seeded, make_user)

    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        batch = AggregationBatch.objects.get(reference="AGG-P6-SECURITY")
        producer = Producer.objects.get(display_name="Phase 6 Test Producer")
        collection = CollectionRecord.objects.create(
            organisation_id=seeded["org_a"],
            batch=batch,
            producer=producer,
            commodity=Commodity.objects.get(code="MAIZE"),
            quantity=Decimal("20"),
            unit=MeasurementUnit.objects.get(code="kg"),
            collection_date=DATE,
            outcome=CollectionOutcome.ACCEPTED,
        )

    receipt = wh.create_receipt(
        officer,
        seeded["org_a"],
        {
            "source_collection_id": collection.pk,
            "location_id": seeded["location_id"],
            "quantity": "20",
            "receipt_date": DATE,
        },
    )
    assert receipt["status"] == "posted"

    issue = wh.create_issue(
        officer,
        seeded["org_a"],
        {
            "lot_id": seeded["lot_id"],
            "location_id": seeded["location_id"],
            "quantity": "10",
            "operation_date": DATE,
        },
    )
    assert issue["status"] == "posted"

    count = wh.create_count(
        officer, seeded["org_a"], {"location_id": seeded["location_id"]}
    )
    assert count["status"] == "open"
    wh.add_count_line(
        officer,
        seeded["org_a"],
        count["id"],
        {"lot_id": seeded["lot_id"], "counted_quantity": "110"},
    )
    wh.add_count_line(
        officer,
        seeded["org_a"],
        count["id"],
        {"lot_id": receipt["lot_id"], "counted_quantity": "20"},
    )
    # Officers may perform counts, but a supervisor must approve completion
    # because completion posts any count variances into the stock ledger.
    with pytest.raises(PermissionDenied, match="permission"):
        wh.complete_count(officer, seeded["org_a"], count["id"], {})

    with pytest.raises(PermissionDenied, match="permission"):
        wh.create_adjustment(
            officer,
            seeded["org_a"],
            {
                "lot_id": seeded["lot_id"],
                "location_id": seeded["location_id"],
                "quantity": "1",
                "direction": "out",
                "reason_code": "damage",
                "operation_date": DATE,
            },
        )

    completed = wh.complete_count(seeded["user_a"], seeded["org_a"], count["id"], {})
    assert completed["status"] == "completed"


def test_movement_append_only_no_update(seeded):
    _require_postgres()
    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        movement = InventoryMovement.objects.get(lot_id=seeded["lot_id"])
        movement.quantity = Decimal("999")
        with pytest.raises(PermissionError, match="append-only"):
            movement.save()

        with pytest.raises(DatabaseError):
            with transaction.atomic():
                InventoryMovement.objects.filter(pk=movement.pk).update(quantity=Decimal("999"))


def test_lot_immutability_no_update(seeded):
    _require_postgres()
    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        lot = StockLot.objects.get(pk=seeded["lot_id"])
        lot.grade_id = None
        with pytest.raises(PermissionError, match="immutable"):
            lot.save()

        with pytest.raises(PermissionError, match="cannot be deleted"):
            lot.delete()

        with pytest.raises(DatabaseError):
            with transaction.atomic():
                StockLot.objects.filter(pk=lot.pk).update(commodity_id=lot.commodity_id)


def test_balance_derived_from_movements(seeded):
    _require_postgres()
    wh.create_issue(
        seeded["user_a"],
        seeded["org_a"],
        {
            "lot_id": seeded["lot_id"],
            "location_id": seeded["location_id"],
            "quantity": "30",
            "operation_date": DATE,
        },
    )

    balances = wh.list_balances(
        seeded["user_a"], seeded["org_a"], lot_id=seeded["lot_id"]
    )
    reported_total = sum(Decimal(row["quantity_on_hand"]) for row in balances)

    with tenant_context(seeded["org_a"], seeded["user_a"].pk, seeded["user_a"].email):
        ledger_total = (
            InventoryMovement.objects.filter(lot_id=seeded["lot_id"]).aggregate(total=Sum("quantity"))[
                "total"
            ]
            or Decimal("0")
        )

    assert reported_total == Decimal("70")
    assert ledger_total == Decimal("70")
    assert reported_total == ledger_total
