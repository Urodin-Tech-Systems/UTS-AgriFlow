"""Phase 4 warehousing concurrency tests (PostgreSQL only).

Authoritative only against PostgreSQL as agriflow_app with RUN_RLS_TESTS=1.
Independent connections/threads race on storage-location / source / lot
row locks. Blocking is proven from PostgreSQL's own lock-wait state:
each thread records pg_backend_pid(), a monitoring connection polls
pg_blocking_pids() (pg_locks tuple-lock inspection as fallback), and
the holder is released only after the contender is observed blocked.
No sleeps or thread-alive checks are used as lock evidence.
"""

import os
import threading
import time
import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import connection, connections
from rest_framework.exceptions import ValidationError

from aggregation.models import AggregationBatch, BatchStatus, CollectionOutcome, CollectionRecord
from commodities.models import Commodity, CommodityCategory, MeasurementUnit
from core.tenancy import tenant_context
from organizations import services
from procurement.models import (
    DeliveryOutcome,
    DeliveryRecord,
    ProcurementRequirement,
    RequirementLine,
)
from procurement.services import update_delivery
from suppliers.models import Producer, ProducerCommodity
from warehousing import services as wh
from warehousing.models import StorageLocation, Warehouse

pytestmark = pytest.mark.django_db(transaction=True)
RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"
DATE = "2026-12-20"


def _require_postgres():
    if connection.vendor != "postgresql":
        if RUN_RLS:
            pytest.fail("Concurrency tests must run on PostgreSQL when RUN_RLS_TESTS=1")
        pytest.skip("Concurrency tests require PostgreSQL (RUN_RLS_TESTS=1)")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        current = cursor.fetchone()[0]
    assert current == "agriflow_app", f"must run as agriflow_app, got {current}"


def _ensure_catalogue():
    tables = [
        "commodities_commoditycategory",
        "commodities_commodity",
        "commodities_measurementunit",
    ]
    with connection.cursor() as cursor:
        for t in tables:
            cursor.execute(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY")
    try:
        category, _ = CommodityCategory.objects.get_or_create(
            slug="cereals", defaults={"name": "Cereals", "sort_order": 1}
        )
        maize, _ = Commodity.objects.get_or_create(
            code="MAIZE", defaults={"category": category, "name": "Maize"}
        )
        soy, _ = Commodity.objects.get_or_create(
            code="SOYBEANS", defaults={"category": category, "name": "Soybeans"}
        )
        kg, _ = MeasurementUnit.objects.get_or_create(
            code="kg", defaults={"name": "Kilogram", "symbol": "kg", "dimension": "mass"}
        )
    finally:
        with connection.cursor() as cursor:
            for t in tables:
                cursor.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
                cursor.execute(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")
    return maize, soy, kg


@pytest.fixture
def ctx(make_user):
    _require_postgres()
    maize, soy, kg = _ensure_catalogue()
    user = make_user(email="whconc@example.test", verified=True)
    org_id = uuid.UUID(services.create_organisation(user, "Warehousing Concurrency Org")["id"])
    return {"user": user, "org_id": org_id, "maize": maize, "soy": soy, "kg": kg}


def _seed(ctx, collection_qty="100", delivery_qty="80"):
    user, org = ctx["user"], ctx["org_id"]
    with tenant_context(org, user.pk, user.email):
        producer = Producer.objects.create(organisation_id=org, display_name="Conc Farmer")
        ProducerCommodity.objects.create(
            organisation_id=org, producer=producer, commodity=ctx["maize"]
        )
        batch = AggregationBatch.objects.create(
            organisation_id=org,
            reference="AGG-P4CONC",
            title="Conc Batch",
            commodity=ctx["maize"],
            unit=ctx["kg"],
            status=BatchStatus.OPEN,
        )
        collection = CollectionRecord.objects.create(
            organisation_id=org,
            batch=batch,
            producer=producer,
            commodity=ctx["maize"],
            quantity=Decimal(collection_qty),
            unit=ctx["kg"],
            collection_date="2026-12-19",
            outcome=CollectionOutcome.ACCEPTED,
        )
        req = ProcurementRequirement.objects.create(
            organisation_id=org, reference="REQ-P4CONC", title="Conc Req", status="open"
        )
        line = RequirementLine.objects.create(
            organisation_id=org,
            requirement=req,
            commodity=ctx["maize"],
            quantity_required=Decimal("500"),
            unit=ctx["kg"],
        )
        delivery = DeliveryRecord.objects.create(
            organisation_id=org,
            requirement_line=line,
            quantity=Decimal(delivery_qty),
            unit=ctx["kg"],
            delivery_date="2026-12-19",
            outcome=DeliveryOutcome.RECEIVED,
        )
    warehouse = wh.create_warehouse(user, org, {"code": "WHCONC", "name": "Conc Depot"})
    loc_a = wh.create_location(user, org, warehouse["id"], {"code": "CONCA", "name": "Bay A"})
    loc_b = wh.create_location(user, org, warehouse["id"], {"code": "CONCB", "name": "Bay B"})
    return {
        "warehouse_id": warehouse["id"],
        "collection_id": collection.pk,
        "delivery_id": delivery.pk,
        "loc_a": loc_a["id"],
        "loc_b": loc_b["id"],
    }


def _actor(ctx):
    return get_user_model().objects.get(pk=ctx["user"].pk)


def _backend_pid():
    connections["default"].ensure_connection()
    with connections["default"].cursor() as cursor:
        cursor.execute("SELECT pg_backend_pid()")
        return cursor.fetchone()[0]


def _assert_blocked_by(contender_pid, holder_pid, timeout=15):
    deadline = time.monotonic() + timeout
    last = "no observation"
    while time.monotonic() < deadline:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_blocking_pids(%s)", [contender_pid])
                blockers = cursor.fetchone()[0] or []
                if holder_pid in blockers:
                    return
                cursor.execute("SELECT to_regclass(%s)::oid", [StorageLocation._meta.db_table])
                loc_oid = cursor.fetchone()[0]
                cursor.execute("SELECT to_regclass(%s)::oid", [Warehouse._meta.db_table])
                wh_oid = cursor.fetchone()[0]
                cursor.execute(
                    "SELECT pid, granted FROM pg_locks "
                    "WHERE locktype='tuple' AND relation IN (%s,%s) AND pid IN (%s,%s)",
                    [loc_oid, wh_oid, contender_pid, holder_pid],
                )
                rows = cursor.fetchall()
            contender_waiting = any(p == contender_pid and not g for p, g in rows)
            holder_holds = any(p == holder_pid and g for p, g in rows)
            last = f"blockers={blockers} tuple_locks={rows}"
            if contender_waiting and holder_holds:
                return
        except Exception as exc:
            last = f"monitoring error: {type(exc).__name__}: {exc}"
        time.sleep(0.05)
    raise AssertionError(
        f"contender pid {contender_pid} never observed blocked by holder pid "
        f"{holder_pid} within {timeout}s (last: {last})"
    )


def _run(holder_fn, contender_fn):
    """holder_fn(locked, release, pids) runs in its own outer transaction."""
    locked, release, contender_ready = threading.Event(), threading.Event(), threading.Event()
    results, pids = {}, {}

    def holder():
        try:
            results["holder"] = holder_fn(locked, release, pids)
        except Exception as exc:
            results["holder_error"] = f"{type(exc).__name__}: {exc}"
            locked.set()
        finally:
            connections["default"].close()

    def contender():
        try:
            pids["contender"] = _backend_pid()
            contender_ready.set()
            results["contender"] = contender_fn()
        except ValidationError as exc:
            results["contender"] = ("validation_error", str(exc))
        except Exception as exc:
            results["contender"] = (type(exc).__name__, str(exc))
        finally:
            contender_ready.set()
            connections["default"].close()

    ht = threading.Thread(target=holder)
    ht.start()
    assert locked.wait(timeout=15), "holder never signalled"
    assert "holder_error" not in results, results
    assert "holder" in pids, "holder did not record pid"
    ct = threading.Thread(target=contender)
    ct.start()
    assert contender_ready.wait(timeout=15), "contender never started"
    _assert_blocked_by(pids["contender"], pids["holder"])
    release.set()
    ht.join(timeout=30)
    ct.join(timeout=30)
    assert not ht.is_alive() and not ct.is_alive()
    assert "holder_error" not in results, results
    return results


def _holder_holding(ctx, work):
    def _fn(locked, release, pids):
        with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
            result = work(_actor(ctx))
            pids["holder"] = _backend_pid()
            locked.set()
            assert release.wait(timeout=20)
        return result

    return _fn


def _seed_lot(ctx, seeded, qty="10"):
    receipt = wh.create_receipt(
        ctx["user"],
        ctx["org_id"],
        {
            "source_collection_id": seeded["collection_id"],
            "location_id": seeded["loc_a"],
            "quantity": qty,
            "receipt_date": DATE,
        },
    )
    return receipt


def test_concurrent_receipts_against_remaining(ctx):
    seeded = _seed(ctx, collection_qty="100")

    def holder_work(actor):
        return wh.create_receipt(
            actor,
            ctx["org_id"],
            {
                "source_collection_id": seeded["collection_id"],
                "location_id": seeded["loc_a"],
                "quantity": "80",
                "receipt_date": DATE,
            },
        )

    def contender():
        return wh.create_receipt(
            _actor(ctx),
            ctx["org_id"],
            {
                "source_collection_id": seeded["collection_id"],
                "location_id": seeded["loc_a"],
                "quantity": "80",
                "receipt_date": DATE,
            },
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    balances = wh.list_balances(ctx["user"], ctx["org_id"])
    assert sum(Decimal(b["quantity_on_hand"]) for b in balances) == Decimal("80")


def test_concurrent_issues_against_last_stock(ctx):
    seeded = _seed(ctx)
    receipt = _seed_lot(ctx, seeded, "10")
    lot_id = receipt["lot_id"]

    def holder_work(actor):
        return wh.create_issue(
            actor,
            ctx["org_id"],
            {
                "lot_id": lot_id,
                "location_id": seeded["loc_a"],
                "quantity": "10",
                "operation_date": DATE,
            },
        )

    def contender():
        return wh.create_issue(
            _actor(ctx),
            ctx["org_id"],
            {
                "lot_id": lot_id,
                "location_id": seeded["loc_a"],
                "quantity": "1",
                "operation_date": DATE,
            },
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    assert wh.list_balances(ctx["user"], ctx["org_id"]) == []


def test_transfer_vs_issue_race(ctx):
    seeded = _seed(ctx)
    receipt = _seed_lot(ctx, seeded, "10")
    lot_id = receipt["lot_id"]

    def holder_work(actor):
        return wh.create_transfer(
            actor,
            ctx["org_id"],
            {
                "lot_id": lot_id,
                "from_location_id": seeded["loc_a"],
                "to_location_id": seeded["loc_b"],
                "quantity": "10",
                "operation_date": DATE,
            },
        )

    def contender():
        return wh.create_issue(
            _actor(ctx),
            ctx["org_id"],
            {
                "lot_id": lot_id,
                "location_id": seeded["loc_a"],
                "quantity": "10",
                "operation_date": DATE,
            },
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    balances = wh.list_balances(ctx["user"], ctx["org_id"])
    at_b = [b for b in balances if b["location_id"] == str(seeded["loc_b"])]
    assert Decimal(at_b[0]["quantity_on_hand"]) == Decimal("10")


def test_receipt_vs_delivery_correction_race(ctx):
    seeded = _seed(ctx)

    def holder_work(actor):
        return wh.create_receipt(
            actor,
            ctx["org_id"],
            {
                "source_delivery_id": seeded["delivery_id"],
                "location_id": seeded["loc_a"],
                "quantity": "30",
                "receipt_date": DATE,
            },
        )

    def contender():
        return update_delivery(
            _actor(ctx),
            ctx["org_id"],
            seeded["delivery_id"],
            {"quantity": Decimal("20"), "unit_id": ctx["kg"].pk, "outcome": "received"},
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"


def test_concurrent_reversals_one_wins(ctx):
    seeded = _seed(ctx)
    receipt = _seed_lot(ctx, seeded, "10")
    issue = wh.create_issue(
        ctx["user"],
        ctx["org_id"],
        {
            "lot_id": receipt["lot_id"],
            "location_id": seeded["loc_a"],
            "quantity": "10",
            "operation_date": DATE,
        },
    )

    def holder_work(actor):
        return wh.reverse_issue(
            actor,
            ctx["org_id"],
            issue["id"],
            {"reversal_reason": "issued in error", "client_mutation_id": "rev-holder"},
        )

    def contender():
        return wh.reverse_issue(
            _actor(ctx),
            ctx["org_id"],
            issue["id"],
            {"reversal_reason": "issued in error", "client_mutation_id": "rev-contender"},
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    balances = wh.list_balances(ctx["user"], ctx["org_id"])
    assert Decimal(balances[0]["quantity_on_hand"]) == Decimal("10")


def test_count_open_vs_receipt_race(ctx):
    seeded = _seed(ctx)
    _seed_lot(ctx, seeded, "10")

    def holder_work(actor):
        return wh.create_count(actor, ctx["org_id"], {"location_id": seeded["loc_a"]})

    def contender():
        return wh.create_receipt(
            _actor(ctx),
            ctx["org_id"],
            {
                "source_collection_id": seeded["collection_id"],
                "location_id": seeded["loc_a"],
                "quantity": "5",
                "receipt_date": DATE,
            },
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    assert "frozen" in results["contender"][1]


def test_count_complete_vs_cancel_race(ctx):
    seeded = _seed(ctx)
    receipt = _seed_lot(ctx, seeded, "10")
    count = wh.create_count(ctx["user"], ctx["org_id"], {"location_id": seeded["loc_a"]})
    wh.add_count_line(
        ctx["user"],
        ctx["org_id"],
        count["id"],
        {"lot_id": receipt["lot_id"], "counted_quantity": "10"},
    )

    def holder_work(actor):
        return wh.complete_count(actor, ctx["org_id"], count["id"], {})

    def contender():
        return wh.cancel_count(
            _actor(ctx),
            ctx["org_id"],
            count["id"],
            {"cancellation_reason": "race loser"},
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    final = wh.get_count(ctx["user"], ctx["org_id"], count["id"])
    assert final["status"] == "completed"


def test_location_archive_vs_receipt_race(ctx):
    seeded = _seed(ctx)

    def holder_work(actor):
        return wh.update_location(actor, ctx["org_id"], seeded["loc_a"], {"status": "archived"})

    def contender():
        return wh.create_receipt(
            _actor(ctx),
            ctx["org_id"],
            {
                "source_collection_id": seeded["collection_id"],
                "location_id": seeded["loc_a"],
                "quantity": "5",
                "receipt_date": DATE,
            },
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["holder"]["status"] == "archived"
    assert results["contender"][0] == "validation_error"
    assert "not active" in results["contender"][1]
    assert wh.list_balances(ctx["user"], ctx["org_id"]) == []


def test_receipt_vs_location_archive_race(ctx):
    seeded = _seed(ctx)

    def holder_work(actor):
        return wh.create_receipt(
            actor,
            ctx["org_id"],
            {
                "source_collection_id": seeded["collection_id"],
                "location_id": seeded["loc_a"],
                "quantity": "5",
                "receipt_date": DATE,
            },
        )

    def contender():
        return wh.update_location(
            _actor(ctx), ctx["org_id"], seeded["loc_a"], {"status": "archived"}
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    assert "stock" in results["contender"][1].lower()
    locations = {
        loc["id"]: loc["status"]
        for loc in wh.list_locations(ctx["user"], ctx["org_id"], seeded["warehouse_id"])
    }
    assert locations[seeded["loc_a"]] == "active"
    balances = wh.list_balances(ctx["user"], ctx["org_id"])
    assert sum(Decimal(b["quantity_on_hand"]) for b in balances) == Decimal("5")


def _archive_all_locations(ctx, seeded):
    for loc_id in (seeded["loc_a"], seeded["loc_b"]):
        wh.update_location(ctx["user"], ctx["org_id"], loc_id, {"status": "archived"})


def test_warehouse_archive_vs_location_creation_race(ctx):
    seeded = _seed(ctx)
    _archive_all_locations(ctx, seeded)

    def holder_work(actor):
        return wh.update_warehouse(
            actor, ctx["org_id"], seeded["warehouse_id"], {"status": "archived"}
        )

    def contender():
        return wh.create_location(
            _actor(ctx),
            ctx["org_id"],
            seeded["warehouse_id"],
            {"code": "CONCNEW", "name": "Race Bay"},
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["holder"]["status"] == "archived"
    assert results["contender"][0] == "validation_error"
    assert "archived warehouse" in results["contender"][1].lower()
    assert len(wh.list_locations(ctx["user"], ctx["org_id"], seeded["warehouse_id"])) == 2


def test_location_creation_vs_warehouse_archive_race(ctx):
    seeded = _seed(ctx)
    _archive_all_locations(ctx, seeded)

    def holder_work(actor):
        return wh.create_location(
            actor,
            ctx["org_id"],
            seeded["warehouse_id"],
            {"code": "CONCNEW", "name": "Race Bay"},
        )

    def contender():
        return wh.update_warehouse(
            _actor(ctx), ctx["org_id"], seeded["warehouse_id"], {"status": "archived"}
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["contender"][0] == "validation_error"
    assert "active storage locations" in results["contender"][1].lower()
    assert (
        wh.get_warehouse(ctx["user"], ctx["org_id"], seeded["warehouse_id"])["status"] == "active"
    )
    assert len(wh.list_locations(ctx["user"], ctx["org_id"], seeded["warehouse_id"])) == 3


def test_warehouse_archive_vs_location_reactivation_race(ctx):
    seeded = _seed(ctx)
    _archive_all_locations(ctx, seeded)

    def holder_work(actor):
        return wh.update_warehouse(
            actor, ctx["org_id"], seeded["warehouse_id"], {"status": "archived"}
        )

    def contender():
        return wh.update_location(_actor(ctx), ctx["org_id"], seeded["loc_a"], {"status": "active"})

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["holder"]["status"] == "archived"
    assert results["contender"][0] == "validation_error"
    assert "warehouse is archived" in results["contender"][1].lower()
    locations = {
        loc["id"]: loc["status"]
        for loc in wh.list_locations(ctx["user"], ctx["org_id"], seeded["warehouse_id"])
    }
    assert set(locations.values()) == {"archived"}


def test_location_reactivation_vs_warehouse_archive_race(ctx):
    seeded = _seed(ctx)
    _archive_all_locations(ctx, seeded)

    def holder_work(actor):
        return wh.update_location(actor, ctx["org_id"], seeded["loc_a"], {"status": "active"})

    def contender():
        return wh.update_warehouse(
            _actor(ctx), ctx["org_id"], seeded["warehouse_id"], {"status": "archived"}
        )

    results = _run(_holder_holding(ctx, holder_work), contender)
    assert results["holder"]["status"] == "active"
    assert results["contender"][0] == "validation_error"
    assert "active storage locations" in results["contender"][1].lower()
    assert (
        wh.get_warehouse(ctx["user"], ctx["org_id"], seeded["warehouse_id"])["status"] == "active"
    )
    locations = {
        loc["id"]: loc["status"]
        for loc in wh.list_locations(ctx["user"], ctx["org_id"], seeded["warehouse_id"])
    }
    assert locations[seeded["loc_a"]] == "active"
