"""Procurement requirement, sourcing and delivery services (Phase 3).

Every operation verifies membership + permission server-side via
``organizations.services.require_permission``, then runs inside the
transaction-local ``tenant_context`` so PostgreSQL RLS enforces the same
boundary. Fulfilment is derived from received deliveries; accepted
deliveries may never over-fulfil a line. No inventory or financial
records are created here.
"""

from decimal import Decimal

from django.db.models import Sum
from django.http import Http404
from rest_framework.exceptions import ValidationError

from commodities.models import Commodity, CommodityGrade, MeasurementUnit
from core.audit import record_audit
from core.tenancy import tenant_context
from organizations.services import require_permission
from procurement.models import (
    DeliveryOutcome,
    DeliveryRecord,
    ProcurementRequirement,
    RequirementLine,
    RequirementStatus,
    SourcingRecord,
    SourcingStatus,
)
from suppliers.models import Producer, ProducerCommodity, ProductionLocation

VIEW = "procurement.view"
MANAGE = "procurement.manage"

# Manual transitions only; partially_fulfilled/fulfilled are derived.
REQUIREMENT_TRANSITIONS = {
    RequirementStatus.DRAFT: {
        RequirementStatus.OPEN,
        RequirementStatus.CANCELLED,
        RequirementStatus.EXPIRED,
    },
    RequirementStatus.OPEN: {RequirementStatus.CANCELLED, RequirementStatus.EXPIRED},
    RequirementStatus.PARTIALLY_FULFILLED: {RequirementStatus.CANCELLED, RequirementStatus.EXPIRED},
    RequirementStatus.FULFILLED: set(),
    RequirementStatus.CANCELLED: set(),
    RequirementStatus.EXPIRED: set(),
}

SOURCING_TRANSITIONS = {
    SourcingStatus.PLANNED: {
        SourcingStatus.COMMITTED,
        SourcingStatus.RECEIVED,
        SourcingStatus.CANCELLED,
    },
    SourcingStatus.COMMITTED: {SourcingStatus.RECEIVED, SourcingStatus.CANCELLED},
    SourcingStatus.RECEIVED: set(),
    SourcingStatus.CANCELLED: set(),
}


def _dec(value):
    return str(value) if value is not None else None


def _generate_reference(org_id, model, prefix):
    count = model.objects.filter(organisation_id=org_id).count() + 1
    while True:
        candidate = f"{prefix}-{count:04d}"
        if not model.objects.filter(organisation_id=org_id, reference=candidate).exists():
            return candidate
        count += 1


def _received_total(line_id):
    total = DeliveryRecord.objects.filter(
        requirement_line_id=line_id, outcome=DeliveryOutcome.RECEIVED
    ).aggregate(total=Sum("quantity"))["total"]
    return total or Decimal("0")


def _line_dict(line):
    delivered = _received_total(line.pk)
    return {
        "id": str(line.pk),
        "requirement_id": str(line.requirement_id),
        "commodity_id": str(line.commodity_id),
        "commodity_name": line.commodity.name if line.commodity else None,
        "commodity_code": line.commodity.code if line.commodity else None,
        "grade_id": str(line.grade_id) if line.grade_id else None,
        "grade_name": line.grade.name if line.grade else None,
        "quantity_required": _dec(line.quantity_required),
        "quantity_delivered": _dec(delivered),
        "quantity_remaining": _dec(max(line.quantity_required - delivered, Decimal("0"))),
        "unit_id": str(line.unit_id),
        "unit_code": line.unit.code if line.unit else None,
    }


def _requirement_dict(req, lines=None):
    if lines is None:
        lines = list(req.lines.select_related("commodity", "grade", "unit"))
    line_dicts = [_line_dict(line) for line in lines]
    return {
        "id": str(req.pk),
        "organisation_id": str(req.organisation_id),
        "reference": req.reference,
        "title": req.title,
        "description": req.description,
        "required_by_date": req.required_by_date.isoformat() if req.required_by_date else None,
        "delivery_location": req.delivery_location,
        "delivery_district": req.delivery_district,
        "target_price_per_unit": _dec(req.target_price_per_unit),
        "target_currency": req.target_currency,
        "status": req.status,
        "notes": req.notes,
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None,
        "lines": line_dicts,
    }


def _delivery_dict(d):
    return {
        "id": str(d.pk),
        "organisation_id": str(d.organisation_id),
        "requirement_id": str(d.requirement_line.requirement_id),
        "requirement_line_id": str(d.requirement_line_id),
        "aggregation_batch_id": str(d.aggregation_batch_id) if d.aggregation_batch_id else None,
        "aggregation_batch_reference": (
            d.aggregation_batch.reference if d.aggregation_batch else None
        ),
        "quantity": _dec(d.quantity),
        "unit_id": str(d.unit_id),
        "unit_code": d.unit.code if d.unit else None,
        "grade_id": str(d.grade_id) if d.grade_id else None,
        "grade_name": d.grade.name if d.grade else None,
        "delivery_date": d.delivery_date.isoformat() if d.delivery_date else None,
        "delivery_location": d.delivery_location,
        "outcome": d.outcome,
        "notes": d.notes,
        "recorded_by_email": d.recorded_by.email if d.recorded_by else None,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


def _sourcing_dict(s):
    return {
        "id": str(s.pk),
        "organisation_id": str(s.organisation_id),
        "requirement_id": str(s.requirement_line.requirement_id),
        "requirement_line_id": str(s.requirement_line_id),
        "producer_id": str(s.producer_id),
        "producer_name": s.producer.display_name if s.producer else None,
        "production_location_id": str(s.production_location_id)
        if s.production_location_id
        else None,
        "production_location_name": (s.production_location.name if s.production_location else None),
        "quantity": _dec(s.quantity),
        "unit_id": str(s.unit_id),
        "unit_code": s.unit.code if s.unit else None,
        "grade_id": str(s.grade_id) if s.grade_id else None,
        "grade_name": s.grade.name if s.grade else None,
        "sourced_date": s.sourced_date.isoformat() if s.sourced_date else None,
        "status": s.status,
        "notes": s.notes,
        "recorded_by_email": s.recorded_by.email if s.recorded_by else None,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _get_requirement(org_id, requirement_id):
    req = ProcurementRequirement.objects.filter(organisation_id=org_id, pk=requirement_id).first()
    if req is None:
        raise Http404("Procurement requirement not found in this organisation.")
    return req


def _lock_requirement(org_id, requirement_id):
    """Fetch the requirement row FOR UPDATE (PostgreSQL row lock).

    Serialises fulfilment-affecting writes for one requirement so
    concurrent deliveries cannot both pass the over-fulfilment check
    against the same remaining quantity. Callers must already be inside
    ``tenant_context`` (a transaction). On SQLite the lock is a no-op.
    Lock order is always: requirement row first, then child rows.
    """
    req = (
        ProcurementRequirement.objects.select_for_update()
        .filter(organisation_id=org_id, pk=requirement_id)
        .first()
    )
    if req is None:
        raise Http404("Procurement requirement not found in this organisation.")
    return req


def _lock_batch(org_id, batch_id):
    """Fetch an aggregation batch row FOR UPDATE (PostgreSQL row lock).

    Batch-integrity lock coordination (Phase 3 concurrency remediation):
    delivery creation/update must hold the referenced batch's row lock
    before validating its commodity/unit and creating/changing the
    delivery reference -- the same lock ``aggregation.services``
    ``update_batch``/``create_collection`` acquire. This serialises a
    batch commodity/unit change against delivery-reference creation.

    Global lock order (never reversed): (1) procurement requirement row,
    (2) aggregation batch row(s) -- multiple batch ids are always locked
    in sorted order by ``str(pk)`` below callers, (3) delivery row.
    ``aggregation.services`` paths take only the batch lock and never
    wait on requirement/delivery locks afterwards, so no cycle arises.
    Callers must already be inside ``tenant_context``. On SQLite no-op.
    """
    from aggregation.models import AggregationBatch

    batch = (
        AggregationBatch.objects.select_for_update()
        .filter(organisation_id=org_id, pk=batch_id)
        .first()
    )
    if batch is None:
        raise ValidationError(
            {"aggregation_batch_id": ["Unknown aggregation batch in this organisation."]}
        )
    return batch


def _lock_batches(org_id, batch_ids):
    """Lock several batches in deterministic (sorted-by-str-pk) order."""
    locked = {}
    for batch_id in sorted({str(b) for b in batch_ids if b is not None}):
        locked[batch_id] = _lock_batch(org_id, batch_id)
    return locked


def _get_line(org_id, requirement, line_id):
    line = RequirementLine.objects.filter(
        organisation_id=org_id, requirement=requirement, pk=line_id
    ).first()
    if line is None:
        raise Http404("Requirement line not found in this requirement.")
    return line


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


def _recompute_requirement_status(user, org_id, req):
    """Derive partially_fulfilled/fulfilled from received deliveries."""
    if req.status in (
        RequirementStatus.DRAFT,
        RequirementStatus.CANCELLED,
        RequirementStatus.EXPIRED,
    ):
        return req
    lines = list(req.lines.all())
    if not lines:
        return req
    delivered_by_line = {line.pk: _received_total(line.pk) for line in lines}
    all_fulfilled = all(delivered_by_line[line.pk] >= line.quantity_required for line in lines)
    any_delivered = any(total > 0 for total in delivered_by_line.values())
    new_status = req.status
    if all_fulfilled:
        new_status = RequirementStatus.FULFILLED
    elif any_delivered:
        new_status = RequirementStatus.PARTIALLY_FULFILLED
    elif req.status in (
        RequirementStatus.PARTIALLY_FULFILLED,
        RequirementStatus.FULFILLED,
    ):
        new_status = RequirementStatus.OPEN
    if new_status != req.status:
        old = req.status
        req.status = new_status
        req.save(update_fields=["status", "updated_at"])
        record_audit(
            "procurement.requirement_transitioned",
            actor=user,
            organisation_id=org_id,
            target_type="procurement_requirement",
            target_id=str(req.pk),
            metadata={"from": old, "to": new_status, "derived": True},
        )
    return req


# --- Requirements ---------------------------------------------------------


def list_requirements(user, organisation_id, status=None, search=""):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        qs = ProcurementRequirement.objects.filter(organisation_id=organisation_id)
        if status:
            qs = qs.filter(status=status)
        if search:
            qs = qs.filter(title__icontains=search) | qs.filter(reference__icontains=search)
        return [_requirement_dict(r) for r in qs.distinct()]


def create_requirement(user, organisation_id, data):
    require_permission(user, organisation_id, MANAGE)
    lines_data = data.pop("lines")
    with tenant_context(organisation_id, user.pk, user.email):
        reference = data.get("reference") or _generate_reference(
            organisation_id, ProcurementRequirement, "REQ"
        )
        if ProcurementRequirement.objects.filter(
            organisation_id=organisation_id, reference=reference
        ).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        resolved_lines = []
        for line_data in lines_data:
            resolved_lines.append(
                (
                    _resolve_active_commodity(line_data["commodity_id"]),
                    _resolve_grade(line_data.get("grade_id")),
                    _resolve_active_unit(line_data["unit_id"]),
                    line_data["quantity_required"],
                )
            )
        req = ProcurementRequirement.objects.create(
            organisation_id=organisation_id,
            reference=reference,
            status=RequirementStatus.DRAFT,
            created_by=user,
            **{k: v for k, v in data.items() if k != "reference"},
        )
        for commodity, grade, unit, quantity in resolved_lines:
            RequirementLine.objects.create(
                organisation_id=organisation_id,
                requirement=req,
                commodity=commodity,
                grade=grade,
                unit=unit,
                quantity_required=quantity,
            )
        record_audit(
            "procurement.requirement_created",
            actor=user,
            organisation_id=organisation_id,
            target_type="procurement_requirement",
            target_id=str(req.pk),
            metadata={"reference": req.reference, "lines": len(resolved_lines)},
        )
        return _requirement_dict(req)


def get_requirement(user, organisation_id, requirement_id):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        return _requirement_dict(_get_requirement(organisation_id, requirement_id))


def update_requirement(user, organisation_id, requirement_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        req = _get_requirement(organisation_id, requirement_id)
        if req.status in (
            RequirementStatus.CANCELLED,
            RequirementStatus.EXPIRED,
            RequirementStatus.FULFILLED,
        ):
            raise ValidationError({"detail": "This requirement can no longer be modified."})
        if "reference" in data and data["reference"] != req.reference:
            if ProcurementRequirement.objects.filter(
                organisation_id=organisation_id, reference=data["reference"]
            ).exists():
                raise ValidationError(
                    {"reference": ["This reference already exists in your organisation."]}
                )
        for field, value in data.items():
            setattr(req, field, value)
        req.save()
        record_audit(
            "procurement.requirement_updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="procurement_requirement",
            target_id=str(req.pk),
            metadata={"fields": sorted(data.keys())},
        )
        return _requirement_dict(req)


def transition_requirement(user, organisation_id, requirement_id, new_status):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        req = _lock_requirement(organisation_id, requirement_id)
        allowed = REQUIREMENT_TRANSITIONS.get(req.status, set())
        if new_status not in allowed:
            raise ValidationError(
                {"status": [f"Cannot move a requirement from {req.status} to {new_status}."]}
            )
        if new_status == RequirementStatus.OPEN and not req.lines.exists():
            raise ValidationError({"detail": "Add at least one requirement line before opening."})
        old = req.status
        req.status = new_status
        req.save(update_fields=["status", "updated_at"])
        record_audit(
            "procurement.requirement_transitioned",
            actor=user,
            organisation_id=organisation_id,
            target_type="procurement_requirement",
            target_id=str(req.pk),
            metadata={"from": old, "to": new_status},
        )
        return _requirement_dict(req)


def add_requirement_line(user, organisation_id, requirement_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        req = _lock_requirement(organisation_id, requirement_id)
        if req.status not in (RequirementStatus.DRAFT, RequirementStatus.OPEN):
            raise ValidationError(
                {"detail": "Lines can only be added to draft or open requirements."}
            )
        commodity = _resolve_active_commodity(data["commodity_id"])
        grade = _resolve_grade(data.get("grade_id"))
        unit = _resolve_active_unit(data["unit_id"])
        RequirementLine.objects.create(
            organisation_id=organisation_id,
            requirement=req,
            commodity=commodity,
            grade=grade,
            unit=unit,
            quantity_required=data["quantity_required"],
        )
        record_audit(
            "procurement.requirement_line_added",
            actor=user,
            organisation_id=organisation_id,
            target_type="procurement_requirement",
            target_id=str(req.pk),
            metadata={"commodity_code": commodity.code},
        )
        return _requirement_dict(req)


# --- Sourcing -------------------------------------------------------------


def _validate_producer_for_line(org_id, line, producer_id, location_id=None):
    producer = Producer.objects.filter(organisation_id=org_id, pk=producer_id).first()
    if producer is None:
        raise ValidationError({"producer_id": ["Unknown producer in this organisation."]})
    if not ProducerCommodity.objects.filter(
        organisation_id=org_id, producer=producer, commodity_id=line.commodity_id
    ).exists():
        raise ValidationError(
            {"producer_id": ["This producer is not linked to the required commodity."]}
        )
    location = None
    if location_id:
        location = ProductionLocation.objects.filter(
            organisation_id=org_id, producer=producer, pk=location_id
        ).first()
        if location is None:
            raise ValidationError(
                {"production_location_id": ["Location does not belong to this producer."]}
            )
    return producer, location


def list_sourcing(user, organisation_id, requirement_id, line_id=None):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        req = _get_requirement(organisation_id, requirement_id)
        qs = SourcingRecord.objects.select_related(
            "producer", "production_location", "unit", "grade", "requirement_line"
        ).filter(organisation_id=organisation_id, requirement_line__requirement=req)
        if line_id:
            _get_line(organisation_id, req, line_id)
            qs = qs.filter(requirement_line_id=line_id)
        return [_sourcing_dict(s) for s in qs]


def create_sourcing(user, organisation_id, requirement_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        req = _get_requirement(organisation_id, requirement_id)
        if req.status not in (RequirementStatus.OPEN, RequirementStatus.PARTIALLY_FULFILLED):
            raise ValidationError(
                {"detail": "Sourcing can only be recorded against open requirements."}
            )
        line = _get_line(organisation_id, req, data["requirement_line_id"])
        producer, location = _validate_producer_for_line(
            organisation_id, line, data["producer_id"], data.get("production_location_id")
        )
        unit = _resolve_active_unit(data["unit_id"])
        if unit.pk != line.unit_id:
            raise ValidationError({"unit_id": ["Unit must match the requirement line unit."]})
        status = data.get("status") or SourcingStatus.PLANNED
        if status == SourcingStatus.CANCELLED:
            raise ValidationError({"status": ["New sourcing records cannot start as cancelled."]})
        record = SourcingRecord.objects.create(
            organisation_id=organisation_id,
            requirement_line=line,
            producer=producer,
            production_location=location,
            quantity=data["quantity"],
            unit=unit,
            grade=_resolve_grade(data.get("grade_id")),
            sourced_date=data["sourced_date"],
            status=status,
            notes=data.get("notes", ""),
            recorded_by=user,
        )
        record_audit(
            "procurement.sourcing_created",
            actor=user,
            organisation_id=organisation_id,
            target_type="sourcing_record",
            target_id=str(record.pk),
            metadata={"requirement_reference": req.reference, "status": record.status},
        )
        return _sourcing_dict(
            SourcingRecord.objects.select_related(
                "producer", "production_location", "unit", "grade", "requirement_line"
            ).get(pk=record.pk)
        )


def update_sourcing(user, organisation_id, record_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        record = (
            SourcingRecord.objects.select_related(
                "requirement_line", "requirement_line__requirement"
            )
            .filter(organisation_id=organisation_id, pk=record_id)
            .first()
        )
        if record is None:
            raise Http404("Sourcing record not found in this organisation.")
        if "status" in data and data["status"] != record.status:
            allowed = SOURCING_TRANSITIONS.get(record.status, set())
            if data["status"] not in allowed:
                raise ValidationError(
                    {"status": [f"Cannot move sourcing from {record.status} to {data['status']}"]}
                )
        line = record.requirement_line
        if "producer_id" in data or "production_location_id" in data:
            producer, location = _validate_producer_for_line(
                organisation_id,
                line,
                data.get("producer_id", record.producer_id),
                data.get("production_location_id", record.production_location_id),
            )
            record.producer, record.production_location = producer, location
        if "unit_id" in data:
            unit = _resolve_active_unit(data["unit_id"])
            if unit.pk != line.unit_id:
                raise ValidationError({"unit_id": ["Unit must match the requirement line unit."]})
            record.unit = unit
        if "grade_id" in data:
            record.grade = _resolve_grade(data.get("grade_id"))
        for field in ("quantity", "sourced_date", "status", "notes"):
            if field in data:
                setattr(record, field, data[field])
        record.save()
        record_audit(
            "procurement.sourcing_updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="sourcing_record",
            target_id=str(record.pk),
            metadata={"fields": sorted(data.keys())},
        )
        return _sourcing_dict(
            SourcingRecord.objects.select_related(
                "producer", "production_location", "unit", "grade", "requirement_line"
            ).get(pk=record.pk)
        )


# --- Deliveries -----------------------------------------------------------


def _validate_delivery(org_id, line, data, exclude_delivery_id=None, batch=None):
    unit = _resolve_active_unit(data["unit_id"])
    if unit.pk != line.unit_id:
        raise ValidationError({"unit_id": ["Unit must match the requirement line unit."]})
    grade = _resolve_grade(data.get("grade_id"))
    outcome = data.get("outcome") or DeliveryOutcome.RECEIVED
    if outcome == DeliveryOutcome.RECEIVED:
        already = _received_total(line.pk)
        if exclude_delivery_id:
            existing = DeliveryRecord.objects.filter(pk=exclude_delivery_id).first()
            if existing and existing.outcome == DeliveryOutcome.RECEIVED:
                already -= existing.quantity
        if already + data["quantity"] > line.quantity_required:
            raise ValidationError(
                {"quantity": ["This delivery would over-fulfil the requirement line."]}
            )
    # ``batch`` is the row-locked, re-fetched batch supplied by the caller
    # (see _lock_batch / lock order above); never validate against an
    # unlocked read. Callers pass batch=None only when no batch is
    # referenced (aggregation_batch_id empty/None).
    if data.get("aggregation_batch_id"):
        if batch.commodity_id != line.commodity_id or batch.unit_id != line.unit_id:
            raise ValidationError(
                {"aggregation_batch_id": ["Batch commodity/unit must match the requirement line."]}
            )
    return unit, grade, batch, outcome


def list_deliveries(user, organisation_id, requirement_id, line_id=None):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        req = _get_requirement(organisation_id, requirement_id)
        qs = DeliveryRecord.objects.select_related(
            "unit", "grade", "aggregation_batch", "requirement_line"
        ).filter(organisation_id=organisation_id, requirement_line__requirement=req)
        if line_id:
            _get_line(organisation_id, req, line_id)
            qs = qs.filter(requirement_line_id=line_id)
        return [_delivery_dict(d) for d in qs]


def create_delivery(user, organisation_id, requirement_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        # Lock the parent requirement before reading fulfilment totals so
        # concurrent deliveries are serialised (see _lock_requirement).
        req = _lock_requirement(organisation_id, requirement_id)
        if req.status not in (RequirementStatus.OPEN, RequirementStatus.PARTIALLY_FULFILLED):
            raise ValidationError(
                {"detail": "Deliveries can only be recorded against open requirements."}
            )
        line = _get_line(organisation_id, req, data["requirement_line_id"])
        # Lock order: requirement (above) -> batch row -> delivery create.
        locked_batches = _lock_batches(organisation_id, [data.get("aggregation_batch_id")])
        batch = locked_batches.get(str(data.get("aggregation_batch_id")))
        unit, grade, batch, outcome = _validate_delivery(organisation_id, line, data, batch=batch)
        delivery = DeliveryRecord.objects.create(
            organisation_id=organisation_id,
            requirement_line=line,
            aggregation_batch=batch,
            quantity=data["quantity"],
            unit=unit,
            grade=grade,
            delivery_date=data["delivery_date"],
            delivery_location=data.get("delivery_location", ""),
            outcome=outcome,
            notes=data.get("notes", ""),
            recorded_by=user,
        )
        record_audit(
            "procurement.delivery_created",
            actor=user,
            organisation_id=organisation_id,
            target_type="delivery_record",
            target_id=str(delivery.pk),
            metadata={"requirement_reference": req.reference, "outcome": outcome},
        )
        _recompute_requirement_status(user, organisation_id, req)
        return _delivery_dict(
            DeliveryRecord.objects.select_related(
                "unit", "grade", "aggregation_batch", "requirement_line"
            ).get(pk=delivery.pk)
        )


def update_delivery(user, organisation_id, delivery_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        # Lock order: requirement row, then aggregation batch row(s) in
        # deterministic sorted order, then the delivery row (see
        # _lock_batch). An unlocked peek identifies the current/target
        # batch ids; after the delivery lock is taken the merged values
        # are recomputed and any batch not yet locked is locked before
        # validation, so validation always uses a locked, current batch.
        requirement_id = (
            DeliveryRecord.objects.filter(organisation_id=organisation_id, pk=delivery_id)
            .values_list("requirement_line__requirement_id", flat=True)
            .first()
        )
        if requirement_id is None:
            raise Http404("Delivery record not found in this organisation.")
        req = _lock_requirement(organisation_id, requirement_id)
        peeked_batch_id = (
            DeliveryRecord.objects.filter(organisation_id=organisation_id, pk=delivery_id)
            .values_list("aggregation_batch_id", flat=True)
            .first()
        )
        target_batch_id = data.get("aggregation_batch_id", peeked_batch_id)
        locked_batches = _lock_batches(organisation_id, [peeked_batch_id, target_batch_id])
        delivery = (
            DeliveryRecord.objects.select_for_update()
            .filter(organisation_id=organisation_id, pk=delivery_id)
            .first()
        )
        if delivery is None:
            raise Http404("Delivery record not found in this organisation.")
        if req.status in (RequirementStatus.CANCELLED, RequirementStatus.EXPIRED):
            raise ValidationError(
                {"detail": "Deliveries on closed requirements cannot be modified."}
            )
        merged = {
            "unit_id": data.get("unit_id", delivery.unit_id),
            "grade_id": data.get("grade_id", delivery.grade_id),
            "quantity": data.get("quantity", delivery.quantity),
            "outcome": data.get("outcome", delivery.outcome),
            "aggregation_batch_id": data.get("aggregation_batch_id", delivery.aggregation_batch_id),
        }
        if (
            merged["aggregation_batch_id"] is not None
            and str(merged["aggregation_batch_id"]) not in locked_batches
        ):
            locked_batches.update(_lock_batches(organisation_id, [merged["aggregation_batch_id"]]))
        batch = (
            locked_batches.get(str(merged["aggregation_batch_id"]))
            if merged["aggregation_batch_id"]
            else None
        )
        # Phase 4 guardrail: stock already receipted against this
        # delivery fixes its received quantity/outcome. The delivery
        # row lock is held here (and receipts lock this row), order-safe.
        from warehousing.models import HeaderStatus, StockReceipt

        _receipted = StockReceipt.objects.filter(
            organisation_id=organisation_id,
            source_delivery=delivery,
            status=HeaderStatus.POSTED,
        ).aggregate(total=Sum("quantity"))["total"] or Decimal("0")
        if _receipted > 0:
            if merged["outcome"] != DeliveryOutcome.RECEIVED:
                raise ValidationError(
                    {
                        "detail": (
                            "Stock has been receipted against this delivery; "
                            "its outcome cannot be changed."
                        )
                    }
                )
            if Decimal(str(merged["quantity"])) < _receipted:
                raise ValidationError(
                    {
                        "quantity": [
                            "Quantity cannot be reduced below stock already "
                            "receipted against this delivery."
                        ]
                    }
                )
            if merged["aggregation_batch_id"] and str(merged["aggregation_batch_id"]) != str(
                delivery.aggregation_batch_id or ""
            ):
                raise ValidationError(
                    {
                        "aggregation_batch_id": [
                            "Delivery cannot become batch-linked once stock has "
                            "been receipted against it."
                        ]
                    }
                )
        unit, grade, batch, outcome = _validate_delivery(
            organisation_id,
            delivery.requirement_line,
            merged,
            exclude_delivery_id=delivery.pk,
            batch=batch,
        )
        delivery.unit, delivery.grade, delivery.aggregation_batch = unit, grade, batch
        delivery.quantity = merged["quantity"]
        delivery.outcome = outcome
        for field in ("delivery_date", "delivery_location", "notes"):
            if field in data:
                setattr(delivery, field, data[field])
        delivery.save()
        record_audit(
            "procurement.delivery_updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="delivery_record",
            target_id=str(delivery.pk),
            metadata={"fields": sorted(data.keys())},
        )
        _recompute_requirement_status(user, organisation_id, req)
        return _delivery_dict(
            DeliveryRecord.objects.select_related(
                "unit", "grade", "aggregation_batch", "requirement_line"
            ).get(pk=delivery.pk)
        )
