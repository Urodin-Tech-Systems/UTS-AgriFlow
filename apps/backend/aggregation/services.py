"""Aggregation batch and collection services (Phase 3).

Every operation verifies membership + permission server-side, then runs
inside transaction-local ``tenant_context`` under PostgreSQL RLS.
Collections are accepted only against open batches whose commodity/unit
match the record; producers must supply the batch commodity and locations
must belong to the producer. Collections never create inventory.
"""

from decimal import Decimal

from django.db.models import Sum
from django.http import Http404
from rest_framework.exceptions import ValidationError

from aggregation.models import (
    AggregationBatch,
    BatchStatus,
    CollectionOutcome,
    CollectionRecord,
)
from commodities.models import Commodity, CommodityGrade, MeasurementUnit
from core.audit import record_audit
from core.tenancy import tenant_context
from organizations.services import require_permission
from procurement.models import DeliveryRecord
from suppliers.models import Producer, ProducerCommodity, ProductionLocation

VIEW = "aggregation.view"
MANAGE = "aggregation.manage"

BATCH_TRANSITIONS = {
    BatchStatus.PLANNED: {BatchStatus.OPEN, BatchStatus.CANCELLED},
    BatchStatus.OPEN: {BatchStatus.CLOSED, BatchStatus.CANCELLED},
    BatchStatus.CLOSED: set(),
    BatchStatus.CANCELLED: set(),
}


def _dec(value):
    return str(value) if value is not None else None


def _generate_reference(org_id):
    count = AggregationBatch.objects.filter(organisation_id=org_id).count() + 1
    while True:
        candidate = f"AGG-{count:04d}"
        if not AggregationBatch.objects.filter(
            organisation_id=org_id, reference=candidate
        ).exists():
            return candidate
        count += 1


def _accepted_total(batch_id):
    total = CollectionRecord.objects.filter(
        batch_id=batch_id, outcome=CollectionOutcome.ACCEPTED
    ).aggregate(total=Sum("quantity"))["total"]
    return total or Decimal("0")


def _batch_dict(batch):
    return {
        "id": str(batch.pk),
        "organisation_id": str(batch.organisation_id),
        "reference": batch.reference,
        "title": batch.title,
        "description": batch.description,
        "commodity_id": str(batch.commodity_id),
        "commodity_name": batch.commodity.name if batch.commodity else None,
        "commodity_code": batch.commodity.code if batch.commodity else None,
        "unit_id": str(batch.unit_id),
        "unit_code": batch.unit.code if batch.unit else None,
        "grade_id": str(batch.grade_id) if batch.grade_id else None,
        "grade_name": batch.grade.name if batch.grade else None,
        "target_quantity": _dec(batch.target_quantity),
        "quantity_collected": _dec(_accepted_total(batch.pk)),
        "collection_location": batch.collection_location,
        "planned_date": batch.planned_date.isoformat() if batch.planned_date else None,
        "status": batch.status,
        "notes": batch.notes,
        "created_at": batch.created_at.isoformat() if batch.created_at else None,
        "updated_at": batch.updated_at.isoformat() if batch.updated_at else None,
    }


def _collection_dict(c):
    return {
        "id": str(c.pk),
        "organisation_id": str(c.organisation_id),
        "batch_id": str(c.batch_id),
        "producer_id": str(c.producer_id),
        "producer_name": c.producer.display_name if c.producer else None,
        "production_location_id": str(c.production_location_id)
        if c.production_location_id
        else None,
        "production_location_name": c.production_location.name if c.production_location else None,
        "commodity_id": str(c.commodity_id),
        "commodity_name": c.commodity.name if c.commodity else None,
        "quantity": _dec(c.quantity),
        "unit_id": str(c.unit_id),
        "unit_code": c.unit.code if c.unit else None,
        "grade_id": str(c.grade_id) if c.grade_id else None,
        "grade_name": c.grade.name if c.grade else None,
        "collection_date": c.collection_date.isoformat() if c.collection_date else None,
        "outcome": c.outcome,
        "notes": c.notes,
        "recorded_by_email": c.recorded_by.email if c.recorded_by else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


def _get_batch(org_id, batch_id):
    batch = AggregationBatch.objects.filter(organisation_id=org_id, pk=batch_id).first()
    if batch is None:
        raise Http404("Aggregation batch not found in this organisation.")
    return batch


def _lock_batch(org_id, batch_id):
    """Fetch the batch row FOR UPDATE (PostgreSQL row lock).

    Batch-integrity lock coordination (Phase 3 concurrency remediation):
    every service path that creates/changes a reference to a batch, and
    ``update_batch`` itself, must hold this same row lock before reading
    the batch commodity/unit or checking for existing references. That
    serialises "change batch commodity/unit" against "create collection"
    and "create/change delivery" (see procurement.services, lock order:
    requirement row, then batch row(s), then delivery row). Paths here
    take only the batch lock and never wait on a requirement/delivery
    row lock afterwards, so no lock cycle is introduced. Callers must
    already be inside ``tenant_context`` (a transaction); on SQLite the
    lock is a no-op. The returned instance is re-fetched under lock, so
    commodity/unit/status values are current.
    """
    batch = (
        AggregationBatch.objects.select_for_update()
        .filter(organisation_id=org_id, pk=batch_id)
        .first()
    )
    if batch is None:
        raise Http404("Aggregation batch not found in this organisation.")
    return batch


def _resolve_active_commodity(commodity_id):
    commodity = Commodity.objects.filter(pk=commodity_id, is_active=True).first()
    if commodity is None:
        raise ValidationError({"commodity_id": ["Unknown or inactive commodity."]})
    return commodity


def _resolve_active_unit(unit_id):
    unit = MeasurementUnit.objects.filter(pk=unit_id, is_active=True).first()
    if unit is None:
        raise ValidationError({"unit_id": ["Unknown or inactive measurement unit."]})
    return unit


def _resolve_grade(grade_id):
    if not grade_id:
        return None
    grade = CommodityGrade.objects.filter(pk=grade_id, is_active=True).first()
    if grade is None:
        raise ValidationError({"grade_id": ["Unknown or inactive grade."]})
    return grade


def list_batches(user, organisation_id, status=None, commodity_id=None, search=""):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        qs = AggregationBatch.objects.select_related("commodity", "unit", "grade").filter(
            organisation_id=organisation_id
        )
        if status:
            qs = qs.filter(status=status)
        if commodity_id:
            qs = qs.filter(commodity_id=commodity_id)
        if search:
            qs = qs.filter(title__icontains=search) | qs.filter(reference__icontains=search)
        return [_batch_dict(b) for b in qs.distinct()]


def create_batch(user, organisation_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        reference = data.get("reference") or _generate_reference(organisation_id)
        if AggregationBatch.objects.filter(
            organisation_id=organisation_id, reference=reference
        ).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        batch = AggregationBatch.objects.create(
            organisation_id=organisation_id,
            reference=reference,
            title=data["title"],
            description=data.get("description", ""),
            commodity=_resolve_active_commodity(data["commodity_id"]),
            unit=_resolve_active_unit(data["unit_id"]),
            grade=_resolve_grade(data.get("grade_id")),
            target_quantity=data.get("target_quantity"),
            collection_location=data.get("collection_location", ""),
            planned_date=data.get("planned_date"),
            status=BatchStatus.PLANNED,
            notes=data.get("notes", ""),
            created_by=user,
        )
        record_audit(
            "aggregation.batch_created",
            actor=user,
            organisation_id=organisation_id,
            target_type="aggregation_batch",
            target_id=str(batch.pk),
            metadata={"reference": batch.reference},
        )
        return _batch_dict(
            AggregationBatch.objects.select_related("commodity", "unit", "grade").get(pk=batch.pk)
        )


def get_batch(user, organisation_id, batch_id):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        return _batch_dict(_get_batch(organisation_id, batch_id))


def update_batch(user, organisation_id, batch_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        # Lock the batch row first, only then check references / change
        # commodity/unit: a concurrent collection/delivery creation
        # either holds this lock first (its reference is then visible to
        # the reference check below) or waits and validates against the
        # updated batch. See _lock_batch.
        batch = _lock_batch(organisation_id, batch_id)
        if batch.status in (BatchStatus.CLOSED, BatchStatus.CANCELLED):
            raise ValidationError({"detail": "This batch can no longer be modified."})
        if "reference" in data and data["reference"] != batch.reference:
            if AggregationBatch.objects.filter(
                organisation_id=organisation_id, reference=data["reference"]
            ).exists():
                raise ValidationError(
                    {"reference": ["This reference already exists in your organisation."]}
                )
        # Commodity/unit are integrity fields once records reference this
        # batch: changing them would strand historical collection and
        # delivery records with the old values. Reject actual changes
        # (re-submitting the same value is a no-op); historical records
        # are never silently rewritten.
        changing = {}
        if "commodity_id" in data and str(data["commodity_id"]) != str(batch.commodity_id):
            changing["commodity_id"] = (
                "Commodity cannot be changed once collections or deliveries reference this batch."
            )
        if "unit_id" in data and str(data["unit_id"]) != str(batch.unit_id):
            changing["unit_id"] = (
                "Unit cannot be changed once collections or deliveries reference this batch."
            )
        if changing and (
            CollectionRecord.objects.filter(organisation_id=organisation_id, batch=batch).exists()
            or DeliveryRecord.objects.filter(
                organisation_id=organisation_id, aggregation_batch=batch
            ).exists()
        ):
            raise ValidationError(changing)
        if changing:
            # Phase 4 guardrail: a stock lot fixes commodity/unit at
            # receipt; changing the batch would strand that lot.
            from warehousing.models import StockLot

            if StockLot.objects.filter(
                organisation_id=organisation_id, aggregation_batch=batch
            ).exists():
                raise ValidationError(changing)
        if "commodity_id" in data:
            batch.commodity = _resolve_active_commodity(data.pop("commodity_id"))
        if "unit_id" in data:
            batch.unit = _resolve_active_unit(data.pop("unit_id"))
        if "grade_id" in data:
            batch.grade = _resolve_grade(data.pop("grade_id"))
        for field, value in data.items():
            setattr(batch, field, value)
        batch.save()
        record_audit(
            "aggregation.batch_updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="aggregation_batch",
            target_id=str(batch.pk),
            metadata={"fields": sorted(data.keys())},
        )
        return _batch_dict(
            AggregationBatch.objects.select_related("commodity", "unit", "grade").get(pk=batch.pk)
        )


def transition_batch(user, organisation_id, batch_id, new_status):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        batch = _lock_batch(organisation_id, batch_id)
        allowed = BATCH_TRANSITIONS.get(batch.status, set())
        if new_status not in allowed:
            raise ValidationError(
                {"status": [f"Cannot move a batch from {batch.status} to {new_status}."]}
            )
        old = batch.status
        batch.status = new_status
        batch.save(update_fields=["status", "updated_at"])
        record_audit(
            "aggregation.batch_transitioned",
            actor=user,
            organisation_id=organisation_id,
            target_type="aggregation_batch",
            target_id=str(batch.pk),
            metadata={"from": old, "to": new_status},
        )
        return _batch_dict(batch)


def list_collections(user, organisation_id, batch_id):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        _get_batch(organisation_id, batch_id)
        qs = CollectionRecord.objects.select_related(
            "producer", "production_location", "commodity", "unit", "grade"
        ).filter(organisation_id=organisation_id, batch_id=batch_id)
        return [_collection_dict(c) for c in qs]


def create_collection(user, organisation_id, batch_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        # Same batch-row lock as update_batch (see _lock_batch): acquired
        # before reading batch commodity/unit/status and before creating
        # the reference, inside this transaction.
        batch = _lock_batch(organisation_id, batch_id)
        if batch.status != BatchStatus.OPEN:
            raise ValidationError(
                {"detail": "Collections can only be recorded against open batches."}
            )
        if data.get("commodity_id") and str(data["commodity_id"]) != str(batch.commodity_id):
            raise ValidationError(
                {"commodity_id": ["Collection commodity must match the batch commodity."]}
            )
        unit = _resolve_active_unit(data["unit_id"])
        if unit.pk != batch.unit_id:
            raise ValidationError({"unit_id": ["Unit must match the batch unit."]})
        producer = Producer.objects.filter(
            organisation_id=organisation_id, pk=data["producer_id"]
        ).first()
        if producer is None:
            raise ValidationError({"producer_id": ["Unknown producer in this organisation."]})
        if not ProducerCommodity.objects.filter(
            organisation_id=organisation_id, producer=producer, commodity_id=batch.commodity_id
        ).exists():
            raise ValidationError(
                {"producer_id": ["This producer is not linked to the batch commodity."]}
            )
        location = None
        if data.get("production_location_id"):
            location = ProductionLocation.objects.filter(
                organisation_id=organisation_id,
                producer=producer,
                pk=data["production_location_id"],
            ).first()
            if location is None:
                raise ValidationError(
                    {"production_location_id": ["Location does not belong to this producer."]}
                )
        record = CollectionRecord.objects.create(
            organisation_id=organisation_id,
            batch=batch,
            producer=producer,
            production_location=location,
            commodity=batch.commodity,
            quantity=data["quantity"],
            unit=unit,
            grade=_resolve_grade(data.get("grade_id")),
            collection_date=data["collection_date"],
            outcome=data.get("outcome") or CollectionOutcome.ACCEPTED,
            notes=data.get("notes", ""),
            recorded_by=user,
        )
        record_audit(
            "aggregation.collection_recorded",
            actor=user,
            organisation_id=organisation_id,
            target_type="collection_record",
            target_id=str(record.pk),
            metadata={"batch_reference": batch.reference, "outcome": record.outcome},
        )
        return _collection_dict(
            CollectionRecord.objects.select_related(
                "producer", "production_location", "commodity", "unit", "grade"
            ).get(pk=record.pk)
        )
