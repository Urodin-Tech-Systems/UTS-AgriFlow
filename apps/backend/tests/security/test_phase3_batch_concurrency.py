"""Phase 3 batch-integrity concurrency tests (PostgreSQL only).

Authoritative only against PostgreSQL as agriflow_app with RUN_RLS_TESTS=1.
Independent connections/threads race on the aggregation-batch row lock.
Blocking is NOT inferred from a sleep: each thread records its own
pg_backend_pid(), and a monitoring connection polls PostgreSQL's own
lock-wait state: pg_blocking_pids() is the primary proof; pg_locks tuple
lock inspection is a fallback diagnostic. The contender backend is
observed blocked by the holder backend, with a bounded deadline that fails explicitly if the wait
never observed. Only then is the holder released. Both transaction
orderings are covered for collections and for procurement deliveries:
mutation-first (reference creation must re-validate and be rejected)
and reference-first (batch mutation must be rejected once the
reference exists). PostgreSQL only: SQLite has no row locks or RLS, so
the module skips there unless RUN_RLS_TESTS=1 (then it fails loudly
rather than silently passing).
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

from aggregation.models import AggregationBatch, BatchStatus, CollectionRecord
from aggregation.services import create_collection, update_batch
from commodities.models import Commodity, CommodityCategory, MeasurementUnit
from core.tenancy import tenant_context
from organizations import services
from procurement.models import (
    DeliveryRecord,
    ProcurementRequirement,
    RequirementLine,
    RequirementStatus,
)
from procurement.services import create_delivery
from suppliers.models import Producer, ProducerCommodity

pytestmark = pytest.mark.django_db(transaction=True)
RUN_RLS = os.environ.get("RUN_RLS_TESTS") == "1"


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
    # transaction=True teardown flushes migrated catalogue seed and the
    # runtime role cannot reseed under RLS; in the pytest DB the runtime
    # role owns catalogue tables, so re-enable RLS around inserts (same
    # approach as test_phase3_rls.py). Tenant tables/policies untouched.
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
    user = make_user(email="batchconc@example.test", verified=True)
    org_id = uuid.UUID(services.create_organisation(user, "Batch Concurrency Org")["id"])
    return {"user": user, "org_id": org_id, "maize": maize, "soy": soy, "kg": kg}


def _seed_batch(ctx, status=BatchStatus.OPEN):
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        producer = Producer.objects.create(
            organisation_id=ctx["org_id"], display_name="Concurrency Farmer"
        )
        ProducerCommodity.objects.create(
            organisation_id=ctx["org_id"], producer=producer, commodity=ctx["maize"]
        )
        batch = AggregationBatch.objects.create(
            organisation_id=ctx["org_id"],
            reference="AGG-CONC-1",
            title="Concurrency Batch",
            commodity=ctx["maize"],
            unit=ctx["kg"],
            status=status,
        )
        return producer.pk, batch.pk


def _backend_pid():
    connections["default"].ensure_connection()
    with connections["default"].cursor() as cursor:
        cursor.execute("SELECT pg_backend_pid()")
        return cursor.fetchone()[0]


def _assert_blocked_by(contender_pid, holder_pid, timeout=15):
    """Fail unless PostgreSQL itself reports contender blocked by holder.

    Primary evidence: pg_blocking_pids(contender_pid) contains holder_pid.
    Fallback diagnostic, used only when the primary blocker list does not
    identify the holder: the contender backend holds an
    UNGRANTED tuple lock on the aggregation-batch relation while the
    holder backend holds a GRANTED tuple lock on that same relation.
    Polling is observation only — it never substitutes for the lock wait;
    on deadline the test fails explicitly with the last observed state.
    """
    table = AggregationBatch._meta.db_table
    deadline = time.monotonic() + timeout
    last = "no observation"
    while time.monotonic() < deadline:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_blocking_pids(%s)", [contender_pid])
                blockers = cursor.fetchone()[0] or []
                if holder_pid in blockers:
                    return
                cursor.execute("SELECT to_regclass(%s)::oid", [table])
                oid = cursor.fetchone()[0]
                cursor.execute(
                    "SELECT pid, granted FROM pg_locks "
                    "WHERE locktype='tuple' AND relation=%s AND pid IN (%s,%s)",
                    [oid, contender_pid, holder_pid],
                )
                rows = cursor.fetchall()
            contender_waiting = any(p == contender_pid and not g for p, g in rows)
            holder_holds = any(p == holder_pid and g for p, g in rows)
            last = f"blockers={blockers} tuple_locks={rows}"
            if contender_waiting and holder_holds:
                return
        except Exception as exc:  # e.g. pg_blocking_pids permission limits
            last = f"monitoring error: {type(exc).__name__}: {exc}"
        time.sleep(0.05)
    raise AssertionError(
        f"contender pid {contender_pid} was never observed blocked by holder "
        f"pid {holder_pid} within {timeout}s (last observation: {last})"
    )


def _run_holder_and_contender(holder_fn, contender_fn):
    locked, release, contender_ready = (
        threading.Event(),
        threading.Event(),
        threading.Event(),
    )
    results, pids = {}, {}

    def holder():
        try:
            results["holder"] = holder_fn(locked, release, pids)
        except Exception as exc:
            results["holder_error"] = f"{type(exc).__name__}: {exc}"
            locked.set()  # never leave the main thread waiting on a dead holder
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
    assert locked.wait(timeout=10), "holder never acquired batch lock"
    assert "holder_error" not in results, results
    assert "holder" in pids, "holder did not record its backend pid"
    ct = threading.Thread(target=contender)
    ct.start()
    assert contender_ready.wait(timeout=10), "contender never started"
    _assert_blocked_by(pids["contender"], pids["holder"])
    # Release only after PostgreSQL lock-wait evidence, never on a timer.
    release.set()
    ht.join(timeout=30)
    ct.join(timeout=30)
    assert not ht.is_alive() and not ct.is_alive()
    assert "holder_error" not in results, results
    return results


def _lock_and_mutate(ctx, batch_id, locked, release, pids):
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        batch = (
            AggregationBatch.objects.select_for_update()
            .filter(organisation_id=ctx["org_id"], pk=batch_id)
            .first()
        )
        pids["holder"] = _backend_pid()
        locked.set()
        assert release.wait(timeout=15)
        batch.commodity = ctx["soy"]
        batch.save(update_fields=["commodity", "updated_at"])
    return "mutated"


def _assert_no_stale_references(ctx, batch_id):
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        batch = AggregationBatch.objects.get(pk=batch_id)
        for rec in CollectionRecord.objects.filter(batch_id=batch_id):
            assert rec.commodity_id == batch.commodity_id and rec.unit_id == batch.unit_id
        return batch


def test_batch_mutation_vs_collection_creation(ctx):
    producer_id, batch_id = _seed_batch(ctx)

    def contender():
        actor = get_user_model().objects.get(pk=ctx["user"].pk)
        return create_collection(
            actor,
            ctx["org_id"],
            batch_id,
            {
                "producer_id": producer_id,
                "quantity": Decimal("10"),
                "unit_id": ctx["kg"].pk,
                "collection_date": "2026-12-20",
            },
        )

    results = _run_holder_and_contender(
        lambda locked_ev, release_ev, pids: _lock_and_mutate(
            ctx, batch_id, locked_ev, release_ev, pids
        ),
        contender,
    )
    assert results["contender"][0] == "validation_error", results
    batch = _assert_no_stale_references(ctx, batch_id)
    assert batch.commodity_id == ctx["soy"].pk
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        assert CollectionRecord.objects.filter(batch_id=batch_id).count() == 0


def test_collection_first_blocks_batch_mutation(ctx):
    producer_id, batch_id = _seed_batch(ctx)

    def holder(locked, release, pids):
        actor = get_user_model().objects.get(pk=ctx["user"].pk)
        # Outer tenant transaction stays open after the real service call
        # (whose own tenant_context nests as a savepoint), holding the
        # batch lock create_collection() acquired, with the new
        # collection still uncommitted until release.
        with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
            create_collection(
                actor,
                ctx["org_id"],
                batch_id,
                {
                    "producer_id": producer_id,
                    "quantity": Decimal("10"),
                    "unit_id": ctx["kg"].pk,
                    "collection_date": "2026-12-20",
                },
            )
            pids["holder"] = _backend_pid()
            locked.set()
            assert release.wait(timeout=15)
        return "referenced"

    def contender():
        actor = get_user_model().objects.get(pk=ctx["user"].pk)
        return update_batch(actor, ctx["org_id"], batch_id, {"commodity_id": ctx["soy"].pk})

    results = _run_holder_and_contender(holder, contender)
    assert results["contender"][0] == "validation_error", results
    batch = _assert_no_stale_references(ctx, batch_id)
    assert batch.commodity_id == ctx["maize"].pk
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        assert CollectionRecord.objects.filter(batch_id=batch_id).count() == 1


def test_batch_mutation_vs_delivery_creation(ctx):
    _producer_id, batch_id = _seed_batch(ctx, status=BatchStatus.PLANNED)
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        req = ProcurementRequirement.objects.create(
            organisation_id=ctx["org_id"],
            reference="REQ-CONC-BATCH-1",
            title="Concurrency Requirement",
            status=RequirementStatus.OPEN,
        )
        line = RequirementLine.objects.create(
            organisation_id=ctx["org_id"],
            requirement=req,
            commodity=ctx["maize"],
            quantity_required=Decimal("100"),
            unit=ctx["kg"],
        )
        req_id, line_id = req.pk, line.pk

    def contender():
        actor = get_user_model().objects.get(pk=ctx["user"].pk)
        return create_delivery(
            actor,
            ctx["org_id"],
            req_id,
            {
                "requirement_line_id": line_id,
                "quantity": Decimal("10"),
                "unit_id": ctx["kg"].pk,
                "aggregation_batch_id": batch_id,
                "delivery_date": "2026-12-20",
            },
        )

    results = _run_holder_and_contender(
        lambda locked_ev, release_ev, pids: _lock_and_mutate(
            ctx, batch_id, locked_ev, release_ev, pids
        ),
        contender,
    )
    assert results["contender"][0] == "validation_error", results
    batch = _assert_no_stale_references(ctx, batch_id)
    assert batch.commodity_id == ctx["soy"].pk
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        assert DeliveryRecord.objects.filter(aggregation_batch_id=batch_id).count() == 0


def test_delivery_first_blocks_batch_mutation(ctx):
    _producer_id, batch_id = _seed_batch(ctx)
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        req = ProcurementRequirement.objects.create(
            organisation_id=ctx["org_id"],
            reference="REQ-CONC-BATCH-2",
            title="Delivery-first Requirement",
            status=RequirementStatus.OPEN,
        )
        line = RequirementLine.objects.create(
            organisation_id=ctx["org_id"],
            requirement=req,
            commodity=ctx["maize"],
            quantity_required=Decimal("100"),
            unit=ctx["kg"],
        )
        req_id, line_id = req.pk, line.pk

    def holder(locked, release, pids):
        actor = get_user_model().objects.get(pk=ctx["user"].pk)
        # Outer tenant transaction stays open after the real service call
        # (requirement lock -> batch lock -> delivery create, nested as
        # savepoints), holding the batch lock with the delivery still
        # uncommitted until release.
        with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
            create_delivery(
                actor,
                ctx["org_id"],
                req_id,
                {
                    "requirement_line_id": line_id,
                    "quantity": Decimal("10"),
                    "unit_id": ctx["kg"].pk,
                    "aggregation_batch_id": batch_id,
                    "delivery_date": "2026-12-20",
                },
            )
            pids["holder"] = _backend_pid()
            locked.set()
            assert release.wait(timeout=15)
        return "referenced"

    def contender():
        actor = get_user_model().objects.get(pk=ctx["user"].pk)
        return update_batch(actor, ctx["org_id"], batch_id, {"commodity_id": ctx["soy"].pk})

    results = _run_holder_and_contender(holder, contender)
    assert results["contender"][0] == "validation_error", results
    batch = _assert_no_stale_references(ctx, batch_id)
    assert batch.commodity_id == ctx["maize"].pk
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        deliveries = list(DeliveryRecord.objects.filter(aggregation_batch_id=batch_id))
        assert len(deliveries) == 1
        assert deliveries[0].requirement_line.commodity_id == batch.commodity_id
        assert deliveries[0].requirement_line.unit_id == batch.unit_id
