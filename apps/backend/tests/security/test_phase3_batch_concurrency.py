"""Phase 3 batch-integrity concurrency tests (PostgreSQL only).

Authoritative only against PostgreSQL as agriflow_app with RUN_RLS_TESTS=1.
Independent connections/threads race on the aggregation-batch row lock:
a holder thread takes select_for_update() on the batch and signals an
event, then the contender service call must block until the holder
commits. Real cross-connection races, not sequential tests. PostgreSQL
only: SQLite has no row locks or RLS, so the module skips there unless
RUN_RLS_TESTS=1 (then it fails loudly rather than silently passing).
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


def _run_holder_and_contender(holder_fn, contender_fn):
    locked, release = threading.Event(), threading.Event()
    results = {}

    def holder():
        try:
            results["holder"] = holder_fn(locked, release)
        except Exception as exc:
            results["holder_error"] = f"{type(exc).__name__}: {exc}"
        finally:
            connections["default"].close()

    def contender():
        try:
            results["contender"] = contender_fn()
        except ValidationError as exc:
            results["contender"] = ("validation_error", str(exc))
        except Exception as exc:
            results["contender"] = (type(exc).__name__, str(exc))
        finally:
            connections["default"].close()

    ht = threading.Thread(target=holder)
    ht.start()
    assert locked.wait(timeout=10), "holder never acquired batch lock"
    ct = threading.Thread(target=contender)
    ct.start()
    time.sleep(0.75)
    was_blocked = ct.is_alive() and "contender" not in results
    release.set()
    ht.join(timeout=30)
    ct.join(timeout=30)
    assert not ht.is_alive() and not ct.is_alive()
    assert was_blocked, "contender did not block on batch row lock"
    assert "holder_error" not in results, results
    return results


def _lock_and_mutate(ctx, batch_id, locked, release):
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        batch = (
            AggregationBatch.objects.select_for_update()
            .filter(organisation_id=ctx["org_id"], pk=batch_id)
            .first()
        )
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
        lambda locked_ev, release_ev: _lock_and_mutate(ctx, batch_id, locked_ev, release_ev),
        contender,
    )
    assert results["contender"][0] == "validation_error", results
    batch = _assert_no_stale_references(ctx, batch_id)
    assert batch.commodity_id == ctx["soy"].pk
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        assert CollectionRecord.objects.filter(batch_id=batch_id).count() == 0


def test_collection_first_blocks_batch_mutation(ctx):
    producer_id, batch_id = _seed_batch(ctx)

    def holder(locked, release):
        with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
            batch = (
                AggregationBatch.objects.select_for_update()
                .filter(organisation_id=ctx["org_id"], pk=batch_id)
                .first()
            )
            CollectionRecord.objects.create(
                organisation_id=ctx["org_id"],
                batch=batch,
                producer_id=producer_id,
                commodity=batch.commodity,
                quantity=Decimal("10"),
                unit=batch.unit,
                collection_date="2026-12-20",
            )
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
        lambda locked_ev, release_ev: _lock_and_mutate(ctx, batch_id, locked_ev, release_ev),
        contender,
    )
    assert results["contender"][0] == "validation_error", results
    batch = _assert_no_stale_references(ctx, batch_id)
    assert batch.commodity_id == ctx["soy"].pk
    with tenant_context(ctx["org_id"], ctx["user"].pk, ctx["user"].email):
        assert DeliveryRecord.objects.filter(aggregation_batch_id=batch_id).count() == 0
