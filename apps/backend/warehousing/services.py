"""Warehousing services (Phase 4): ledger-derived stock with row locks.

Lock order (never reversed, no cycles with Phases 2-3):
  (1) procurement requirement row, (2) aggregation batch row(s) sorted,
  (3) delivery row, (4) warehouse row (warehouse/location lifecycle
  only, always before its locations), (5) storage-location row(s)
  sorted by str(pk), (6) stock header / stock-count row, (7) stock-lot
  row(s) sorted.
Receipt creation locks location(s) then the source row (collection or
delivery) -- it never takes requirement/batch locks after location
locks, and update_delivery (requirement->batch->delivery) reads
receipts only after holding the delivery lock, so no cycle arises.
Warehouse lifecycle locks use FOR NO KEY UPDATE so they stay compatible
with the FOR KEY SHARE locks taken by stock operations' foreign-key
checks on the warehouse row while those operations hold location locks.

Every stock-affecting operation locks affected locations first, checks
the open-count freeze, then re-derives balances/remaining quantities
after locking. Reversals follow the same protocol and post
compensating movements only. Location and warehouse archival lock the
warehouse row before the relevant location row(s) and only evaluate
derived balances after those locks are held.
"""

from decimal import Decimal

from django.db.models import Sum
from django.http import Http404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from aggregation.models import CollectionOutcome, CollectionRecord
from commodities.models import MeasurementUnit
from core.audit import record_audit
from core.tenancy import tenant_context
from organizations.services import require_permission
from procurement.models import DeliveryOutcome, DeliveryRecord
from warehousing.models import (
    AdjustmentDirection,
    AdjustmentReason,
    CountStatus,
    HeaderStatus,
    InventoryMovement,
    MovementType,
    RecordStatus,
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

VIEW = "inventory.view"
MANAGE = "inventory.manage"
ADJUST = "inventory.adjust"
W_VIEW = "warehouse.view"
W_MANAGE = "warehouse.manage"


def _dec(v):
    return str(v) if v is not None else None


def _ds(v):
    if v is None:
        return None
    return v.isoformat() if hasattr(v, "isoformat") else str(v)


def _gen_ref(org_id, model, prefix):
    n = model.objects.filter(organisation_id=org_id).count() + 1
    while True:
        cand = f"{prefix}-{n:04d}"
        if not model.objects.filter(organisation_id=org_id, reference=cand).exists():
            return cand
        n += 1


def _sorted_ids(ids):
    return sorted({str(i) for i in ids if i})


def _lock_locations(org_id, ids):
    out = {}
    for loc_id in _sorted_ids(ids):
        loc = (
            StorageLocation.objects.select_for_update()
            .filter(pk=loc_id, organisation_id=org_id)
            .first()
        )
        if loc is None:
            raise ValidationError({"detail": "Unknown storage location in this organisation."})
        out[str(loc.pk)] = loc
    return out


def _lock_lots(org_id, ids):
    out = {}
    for lot_id in _sorted_ids(ids):
        lot = StockLot.objects.select_for_update().filter(pk=lot_id, organisation_id=org_id).first()
        if lot is None:
            raise ValidationError({"detail": "Unknown stock lot in this organisation."})
        out[str(lot.pk)] = lot
    return out


def _lock_warehouse(org_id, warehouse_id):
    w = (
        Warehouse.objects.select_for_update(no_key=True)
        .filter(pk=warehouse_id, organisation_id=org_id)
        .first()
    )
    if w is None:
        raise Http404("Warehouse not found in this organisation.")
    return w


def _lock_warehouse_locations(org_id, warehouse_id):
    ids = StorageLocation.objects.filter(
        organisation_id=org_id, warehouse_id=warehouse_id
    ).values_list("pk", flat=True)
    return list(_lock_locations(org_id, ids).values())


def _location_has_stock(org_id, location_id):
    rows = (
        InventoryMovement.objects.filter(organisation_id=org_id, location_id=location_id)
        .values("lot_id")
        .annotate(total=Sum("quantity"))
    )
    return any(row["total"] for row in rows)


def _assert_location_archivable(org_id, location):
    if StockCount.objects.filter(
        organisation_id=org_id, location_id=location.pk, status=CountStatus.OPEN
    ).exists():
        raise ValidationError(
            {
                "detail": (
                    "Cannot archive storage location while a stock count is open. "
                    "Complete or cancel the count first."
                )
            }
        )
    if _location_has_stock(org_id, location.pk):
        raise ValidationError(
            {
                "detail": (
                    "Cannot archive storage location while it holds stock. "
                    "Transfer or issue all stock out first."
                )
            }
        )


def _assert_warehouse_archivable(org_id, locations):
    if any(loc.status != RecordStatus.ARCHIVED for loc in locations):
        raise ValidationError(
            {
                "detail": (
                    "Cannot archive warehouse while active storage locations remain. "
                    "Archive all locations first."
                )
            }
        )
    if any(_location_has_stock(org_id, loc.pk) for loc in locations):
        raise ValidationError(
            {
                "detail": (
                    "Cannot archive warehouse while stock remains in its locations. "
                    "Transfer or issue all stock out first."
                )
            }
        )


def _check_not_frozen(org_id, location_ids):
    ids = _sorted_ids(location_ids)
    if (
        ids
        and StockCount.objects.filter(
            organisation_id=org_id, location_id__in=ids, status=CountStatus.OPEN
        ).exists()
    ):
        raise ValidationError(
            {"detail": "Location is frozen by an open stock count; stock operations are blocked."}
        )


def _balance(org_id, lot_id, location_id=None):
    qs = InventoryMovement.objects.filter(organisation_id=org_id, lot_id=lot_id)
    if location_id:
        qs = qs.filter(location_id=location_id)
    total = qs.aggregate(t=Sum("quantity"))["t"]
    return total or Decimal("0")


def _receipted_total(org_id, collection_id=None, delivery_id=None):
    qs = StockReceipt.objects.filter(organisation_id=org_id, status=HeaderStatus.POSTED)
    if collection_id:
        qs = qs.filter(source_collection_id=collection_id)
    if delivery_id:
        qs = qs.filter(source_delivery_id=delivery_id)
    return qs.aggregate(t=Sum("quantity"))["t"] or Decimal("0")


def _has_subsequent(org_id, lot_id, after_ts, exclude_ids=()):
    qs = InventoryMovement.objects.filter(
        organisation_id=org_id, lot_id=lot_id, created_at__gt=after_ts
    )
    if exclude_ids:
        qs = qs.exclude(pk__in=list(exclude_ids))
    return qs.exists()


def _movement(org_id, user, lot, location, mtype, qty, **kw):
    return InventoryMovement.objects.create(
        organisation_id=org_id,
        lot=lot,
        location=location,
        movement_type=mtype,
        quantity=qty,
        actor=user,
        reason=kw.pop("reason", ""),
        **kw,
    )


# --- dicts -----------------------------------------------------------------


def _warehouse_dict(w):
    return {
        "id": str(w.pk),
        "organisation_id": str(w.organisation_id),
        "code": w.code,
        "name": w.name,
        "address": w.address,
        "status": w.status,
        "notes": w.notes,
        "capacity_quantity": _dec(w.capacity_quantity),
        "capacity_unit_id": str(w.capacity_unit_id) if w.capacity_unit_id else None,
        "capacity_unit_code": w.capacity_unit.code if w.capacity_unit else None,
        "created_at": w.created_at.isoformat() if w.created_at else None,
        "updated_at": w.updated_at.isoformat() if w.updated_at else None,
    }


def _location_dict(loc):
    return {
        "id": str(loc.pk),
        "organisation_id": str(loc.organisation_id),
        "warehouse_id": str(loc.warehouse_id),
        "warehouse_code": loc.warehouse.code if loc.warehouse else None,
        "warehouse_name": loc.warehouse.name if loc.warehouse else None,
        "code": loc.code,
        "name": loc.name,
        "zone": loc.zone,
        "status": loc.status,
        "notes": loc.notes,
        "created_at": loc.created_at.isoformat() if loc.created_at else None,
        "updated_at": loc.updated_at.isoformat() if loc.updated_at else None,
    }


def _header_dict(h, extra=None):
    d = {
        "id": str(h.pk),
        "organisation_id": str(h.organisation_id),
        "reference": h.reference,
        "lot_id": str(h.lot_id) if getattr(h, "lot_id", None) else None,
        "quantity": _dec(h.quantity),
        "status": h.status,
        "notes": h.notes,
        "created_at": h.created_at.isoformat() if h.created_at else None,
        "reversal_reason": h.reversal_reason,
        "reversed_at": h.reversed_at.isoformat() if getattr(h, "reversed_at", None) else None,
    }
    if extra:
        d.update(extra)
    return d


def _receipt_dict(r):
    lot = r.lots.first() if hasattr(r, "lots") else None
    source_type = "collection" if r.source_collection_id else "delivery"
    source_id = r.source_collection_id or r.source_delivery_id
    return _header_dict(
        r,
        {
            "operation_date": _ds(r.receipt_date),
            "receipt_date": _ds(r.receipt_date),
            "warehouse_id": str(r.warehouse_id),
            "warehouse_name": r.warehouse.name if r.warehouse else None,
            "location_id": str(r.location_id),
            "location_code": r.location.code if r.location else None,
            "commodity_id": str(r.commodity_id),
            "commodity_name": r.commodity.name if r.commodity else None,
            "commodity_code": r.commodity.code if r.commodity else None,
            "grade_id": str(r.grade_id) if r.grade_id else None,
            "grade_name": r.grade.name if r.grade else None,
            "unit_id": str(r.unit_id),
            "unit_code": r.unit.code if r.unit else None,
            "source_type": source_type,
            "source_id": str(source_id) if source_id else None,
            "source_collection_id": str(r.source_collection_id) if r.source_collection_id else None,
            "source_delivery_id": str(r.source_delivery_id) if r.source_delivery_id else None,
            "lot_id": str(lot.pk) if lot else None,
        },
    )


def _lot_dict(lot):
    receipt = lot.receipt
    prov = {}
    if receipt is not None:
        prov = {
            "receipt_id": str(receipt.pk),
            "receipt_reference": receipt.reference,
            "source_type": "collection" if receipt.source_collection_id else "delivery",
            "source_id": str(receipt.source_collection_id or receipt.source_delivery_id),
        }
        if receipt.source_collection:
            prov["source_reference"] = (
                receipt.source_collection.batch.reference
                if receipt.source_collection.batch
                else None
            )
            prov["batch_reference"] = prov["source_reference"]
        elif receipt.source_delivery:
            prov["source_reference"] = str(receipt.source_delivery_id)
    return {
        "id": str(lot.pk),
        "organisation_id": str(lot.organisation_id),
        "commodity_id": str(lot.commodity_id),
        "commodity_name": lot.commodity.name if lot.commodity else None,
        "commodity_code": lot.commodity.code if lot.commodity else None,
        "grade_id": str(lot.grade_id) if lot.grade_id else None,
        "grade_name": lot.grade.name if lot.grade else None,
        "unit_id": str(lot.unit_id),
        "unit_code": lot.unit.code if lot.unit else None,
        "aggregation_batch_id": str(lot.aggregation_batch_id) if lot.aggregation_batch_id else None,
        "aggregation_batch_reference": lot.aggregation_batch.reference
        if lot.aggregation_batch
        else None,
        "received_date": _ds(lot.received_date),
        "total_balance": _dec(_balance(lot.organisation_id, lot.pk)),
        "provenance": prov,
    }


def _transfer_dict(t):
    return _header_dict(
        t,
        {
            "operation_date": _ds(t.operation_date),
            "from_location_id": str(t.from_location_id),
            "from_location_code": t.from_location.code if t.from_location else None,
            "to_location_id": str(t.to_location_id),
            "to_location_code": t.to_location.code if t.to_location else None,
        },
    )


def _issue_dict(i):
    return _header_dict(
        i,
        {
            "operation_date": _ds(i.operation_date),
            "location_id": str(i.location_id),
            "location_code": i.location.code if i.location else None,
            "destination": i.destination,
        },
    )


def _adjustment_dict(a):
    return _header_dict(
        a,
        {
            "operation_date": _ds(a.operation_date),
            "location_id": str(a.location_id),
            "location_code": a.location.code if a.location else None,
            "direction": a.direction,
            "reason_code": a.reason_code,
            "reason_text": a.reason_text,
            "signed_quantity": _dec(a.signed_quantity),
        },
    )


def _count_dict(c):
    lines = []
    for ln in c.lines.all():
        lines.append(
            {
                "id": str(ln.pk),
                "lot_id": str(ln.lot_id),
                "commodity_code": ln.lot.commodity.code if ln.lot and ln.lot.commodity else None,
                "unit_code": ln.lot.unit.code if ln.lot and ln.lot.unit else None,
                "system_quantity": _dec(ln.system_quantity),
                "counted_quantity": _dec(ln.counted_quantity),
                "variance_quantity": _dec(ln.variance_quantity),
            }
        )
    return {
        "id": str(c.pk),
        "organisation_id": str(c.organisation_id),
        "reference": c.reference,
        "warehouse_id": str(c.warehouse_id),
        "location_id": str(c.location_id),
        "location_code": c.location.code if c.location else None,
        "status": c.status,
        "notes": c.notes,
        "lines": lines,
        "cancellation_reason": c.cancellation_reason,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "completed_at": c.completed_at.isoformat() if c.completed_at else None,
        "cancelled_at": c.cancelled_at.isoformat() if c.cancelled_at else None,
    }


def _movement_dict(m):
    return {
        "id": str(m.pk),
        "organisation_id": str(m.organisation_id),
        "lot_id": str(m.lot_id),
        "location_id": str(m.location_id),
        "location_code": m.location.code if m.location else None,
        "movement_type": m.movement_type,
        "quantity": _dec(m.quantity),
        "receipt_id": str(m.receipt_id) if m.receipt_id else None,
        "transfer_id": str(m.transfer_id) if m.transfer_id else None,
        "issue_id": str(m.issue_id) if m.issue_id else None,
        "adjustment_id": str(m.adjustment_id) if m.adjustment_id else None,
        "count_line_id": str(m.count_line_id) if m.count_line_id else None,
        "reversal_of_id": str(m.reversal_of_id) if m.reversal_of_id else None,
        "reason": m.reason,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


# --- warehouses / locations --------------------------------------------------


def list_warehouses(user, org_id, status=None, search=""):
    require_permission(user, org_id, W_VIEW)
    with tenant_context(org_id, user.pk, user.email):
        qs = Warehouse.objects.select_related("capacity_unit").filter(organisation_id=org_id)
        if status:
            qs = qs.filter(status=status)
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        return [_warehouse_dict(w) for w in qs.distinct()]


def create_warehouse(user, org_id, data):
    require_permission(user, org_id, W_MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        code = (data.get("code") or "").strip()
        if not code:
            code = _gen_code(org_id, Warehouse, "WH")
        if Warehouse.objects.filter(organisation_id=org_id, code=code).exists():
            raise ValidationError({"code": ["This code already exists in your organisation."]})
        unit = None
        if data.get("capacity_unit_id"):
            unit = MeasurementUnit.objects.filter(
                pk=data["capacity_unit_id"], is_active=True
            ).first()
            if unit is None:
                raise ValidationError(
                    {"capacity_unit_id": ["Unknown or inactive measurement unit."]}
                )
        w = Warehouse.objects.create(
            organisation_id=org_id,
            code=code,
            name=data["name"],
            address=data.get("address", ""),
            capacity_quantity=data.get("capacity_quantity"),
            capacity_unit=unit,
            notes=data.get("notes", ""),
            created_by=user,
        )
        record_audit(
            "inventory.warehouse_created",
            actor=user,
            organisation_id=org_id,
            target_type="warehouse",
            target_id=str(w.pk),
            metadata={"code": w.code},
        )
        return _warehouse_dict(w)


def _gen_code(org_id, model, prefix):
    n = model.objects.filter(organisation_id=org_id).count() + 1
    while True:
        cand = f"{prefix}-{n:04d}"
        if not model.objects.filter(organisation_id=org_id, code=cand).exists():
            return cand
        n += 1


def get_warehouse(user, org_id, warehouse_id):
    require_permission(user, org_id, W_VIEW)
    with tenant_context(org_id, user.pk, user.email):
        w = Warehouse.objects.filter(organisation_id=org_id, pk=warehouse_id).first()
        if w is None:
            raise Http404("Warehouse not found in this organisation.")
        return _warehouse_dict(w)


def update_warehouse(user, org_id, warehouse_id, data):
    require_permission(user, org_id, W_MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        w = _lock_warehouse(org_id, warehouse_id)
        target_status = data.get("status", w.status)
        if target_status == RecordStatus.ARCHIVED and w.status != RecordStatus.ARCHIVED:
            locations = _lock_warehouse_locations(org_id, w.pk)
            _assert_warehouse_archivable(org_id, locations)
        if "code" in data and data["code"] != w.code:
            if Warehouse.objects.filter(organisation_id=org_id, code=data["code"]).exists():
                raise ValidationError({"code": ["This code already exists in your organisation."]})
        if "capacity_unit_id" in data:
            uid = data.pop("capacity_unit_id")
            w.capacity_unit = (
                MeasurementUnit.objects.filter(pk=uid, is_active=True).first() if uid else None
            )
            if uid and w.capacity_unit is None:
                raise ValidationError(
                    {"capacity_unit_id": ["Unknown or inactive measurement unit."]}
                )
        for f, v in data.items():
            setattr(w, f, v)
        w.save()
        record_audit(
            "inventory.warehouse_updated",
            actor=user,
            organisation_id=org_id,
            target_type="warehouse",
            target_id=str(w.pk),
            metadata={"fields": sorted(data.keys())},
        )
        return _warehouse_dict(w)


def list_locations(user, org_id, warehouse_id):
    require_permission(user, org_id, W_VIEW)
    with tenant_context(org_id, user.pk, user.email):
        if not Warehouse.objects.filter(organisation_id=org_id, pk=warehouse_id).exists():
            raise Http404("Warehouse not found in this organisation.")
        qs = StorageLocation.objects.select_related("warehouse").filter(
            organisation_id=org_id, warehouse_id=warehouse_id
        )
        return [_location_dict(x) for x in qs]


def create_location(user, org_id, warehouse_id, data):
    require_permission(user, org_id, W_MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        w = _lock_warehouse(org_id, warehouse_id)
        if w.status != RecordStatus.ACTIVE:
            raise ValidationError(
                {"detail": "Cannot create a storage location in an archived warehouse."}
            )
        code = (data.get("code") or "").strip() or _gen_code(org_id, StorageLocation, "LOC")
        if StorageLocation.objects.filter(organisation_id=org_id, code=code).exists():
            raise ValidationError({"code": ["This code already exists in your organisation."]})
        loc = StorageLocation.objects.create(
            organisation_id=org_id,
            warehouse=w,
            code=code,
            name=data["name"],
            zone=data.get("zone", ""),
            notes=data.get("notes", ""),
            created_by=user,
        )
        record_audit(
            "inventory.storage_location_created",
            actor=user,
            organisation_id=org_id,
            target_type="storage_location",
            target_id=str(loc.pk),
            metadata={"code": loc.code},
        )
        return _location_dict(loc)


def update_location(user, org_id, location_id, data):
    require_permission(user, org_id, W_MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        warehouse_id = (
            StorageLocation.objects.filter(organisation_id=org_id, pk=location_id)
            .values_list("warehouse_id", flat=True)
            .first()
        )
        if warehouse_id is None:
            raise Http404("Storage location not found in this organisation.")
        w = _lock_warehouse(org_id, warehouse_id)
        loc = (
            StorageLocation.objects.select_for_update()
            .filter(organisation_id=org_id, pk=location_id)
            .first()
        )
        if loc is None:
            raise Http404("Storage location not found in this organisation.")
        target_status = data.get("status", loc.status)
        if target_status == RecordStatus.ACTIVE and w.status != RecordStatus.ACTIVE:
            raise ValidationError(
                {
                    "detail": (
                        "Cannot reactivate a storage location while its warehouse is archived. "
                        "Reactivate the warehouse first."
                    )
                }
            )
        if target_status == RecordStatus.ARCHIVED and loc.status != RecordStatus.ARCHIVED:
            _assert_location_archivable(org_id, loc)
        if "code" in data and data["code"] != loc.code:
            if StorageLocation.objects.filter(organisation_id=org_id, code=data["code"]).exists():
                raise ValidationError({"code": ["This code already exists in your organisation."]})
        for f, v in data.items():
            setattr(loc, f, v)
        loc.save()
        record_audit(
            "inventory.storage_location_updated",
            actor=user,
            organisation_id=org_id,
            target_type="storage_location",
            target_id=str(loc.pk),
            metadata={"fields": sorted(data.keys())},
        )
        return _location_dict(loc)


# --- receipts ----------------------------------------------------------------


def list_eligible_sources(user, org_id):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        out = []
        for c in CollectionRecord.objects.select_related(
            "commodity", "unit", "grade", "batch", "producer"
        ).filter(organisation_id=org_id, outcome=CollectionOutcome.ACCEPTED):
            remaining = c.quantity - _receipted_total(org_id, collection_id=c.pk)
            if remaining > 0:
                out.append(
                    {
                        "source_type": "collection",
                        "source_id": str(c.pk),
                        "source_collection_id": str(c.pk),
                        "source_delivery_id": None,
                        "quantity": _dec(c.quantity),
                        "remaining_quantity": _dec(remaining),
                        "commodity_id": str(c.commodity_id),
                        "commodity_code": c.commodity.code if c.commodity else None,
                        "unit_id": str(c.unit_id),
                        "unit_code": c.unit.code if c.unit else None,
                        "grade_id": str(c.grade_id) if c.grade_id else None,
                        "date": c.collection_date.isoformat() if c.collection_date else None,
                        "batch_reference": c.batch.reference if c.batch else None,
                        "producer_name": c.producer.display_name if c.producer else None,
                    }
                )
        for d in DeliveryRecord.objects.select_related(
            "unit", "grade", "requirement_line__commodity"
        ).filter(
            organisation_id=org_id, outcome=DeliveryOutcome.RECEIVED, aggregation_batch__isnull=True
        ):
            remaining = d.quantity - _receipted_total(org_id, delivery_id=d.pk)
            if remaining > 0:
                comm = d.requirement_line.commodity if d.requirement_line else None
                out.append(
                    {
                        "source_type": "delivery",
                        "source_id": str(d.pk),
                        "source_collection_id": None,
                        "source_delivery_id": str(d.pk),
                        "quantity": _dec(d.quantity),
                        "remaining_quantity": _dec(remaining),
                        "commodity_id": str(comm.pk) if comm else None,
                        "commodity_code": comm.code if comm else None,
                        "unit_id": str(d.unit_id),
                        "unit_code": d.unit.code if d.unit else None,
                        "grade_id": str(d.grade_id) if d.grade_id else None,
                        "date": d.delivery_date.isoformat() if d.delivery_date else None,
                        "batch_reference": None,
                        "producer_name": None,
                    }
                )
        return out


def _idempotent_receipt(org_id, mutation_id):
    if not mutation_id:
        return None
    return (
        StockReceipt.objects.select_related("warehouse", "location", "commodity", "grade", "unit")
        .filter(organisation_id=org_id, client_mutation_id=mutation_id)
        .first()
    )


def create_receipt(user, org_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        existing = _idempotent_receipt(org_id, data.get("client_mutation_id"))
        if existing:
            return _receipt_dict(existing)
        loc_id = data["location_id"]
        # Peek warehouse for validation; lock location first (lock order).
        locations = _lock_locations(org_id, [loc_id])
        location = locations[str(loc_id)]
        if location.status != RecordStatus.ACTIVE:
            raise ValidationError({"detail": "Storage location is not active."})
        if data.get("warehouse_id") and str(data["warehouse_id"]) != str(location.warehouse_id):
            raise ValidationError({"warehouse_id": ["Location does not belong to this warehouse."]})
        _check_not_frozen(org_id, [loc_id])
        qty = Decimal(str(data["quantity"]))
        if qty <= 0:
            raise ValidationError({"quantity": ["Quantity must be greater than zero."]})
        coll_id = data.get("source_collection_id")
        deliv_id = data.get("source_delivery_id")
        if bool(coll_id) == bool(deliv_id):
            raise ValidationError(
                {"detail": "A receipt must reference exactly one collection or one delivery."}
            )
        batch = None
        if coll_id:
            source = (
                CollectionRecord.objects.select_for_update()
                .filter(organisation_id=org_id, pk=coll_id)
                .first()
            )
            if source is None:
                raise ValidationError(
                    {"source_collection_id": ["Unknown collection in this organisation."]}
                )
            if source.outcome != CollectionOutcome.ACCEPTED:
                raise ValidationError(
                    {"detail": "Only accepted collections can be received into stock."}
                )
            remaining = source.quantity - _receipted_total(org_id, collection_id=source.pk)
            commodity, unit, grade, batch = (
                source.commodity,
                source.unit,
                source.grade,
                source.batch,
            )
        else:
            source = (
                DeliveryRecord.objects.select_for_update()
                .filter(organisation_id=org_id, pk=deliv_id)
                .first()
            )
            if source is None:
                raise ValidationError(
                    {"source_delivery_id": ["Unknown delivery in this organisation."]}
                )
            if source.outcome != DeliveryOutcome.RECEIVED:
                raise ValidationError(
                    {"detail": "Only received deliveries can be received into stock."}
                )
            if source.aggregation_batch_id:
                raise ValidationError(
                    {
                        "detail": (
                            "Batch-linked deliveries are received through "
                            "aggregation collections, not directly."
                        )
                    }
                )
            remaining = source.quantity - _receipted_total(org_id, delivery_id=source.pk)
            commodity, unit, grade = source.requirement_line.commodity, source.unit, source.grade
        if qty > remaining:
            raise ValidationError(
                {"quantity": ["Quantity exceeds the remaining eligible source quantity."]}
            )
        receipt_date = data.get("receipt_date") or data.get("operation_date")
        ref = data.get("reference") or _gen_ref(org_id, StockReceipt, "GRN")
        if StockReceipt.objects.filter(organisation_id=org_id, reference=ref).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        receipt = StockReceipt.objects.create(
            organisation_id=org_id,
            reference=ref,
            source_collection=source if coll_id else None,
            source_delivery=source if deliv_id else None,
            warehouse=location.warehouse,
            location=location,
            commodity=commodity,
            grade=grade,
            unit=unit,
            quantity=qty,
            receipt_date=receipt_date,
            notes=data.get("notes", ""),
            client_mutation_id=data.get("client_mutation_id") or None,
            received_by=user,
        )
        lot = StockLot.objects.create(
            organisation_id=org_id,
            receipt=receipt,
            commodity=commodity,
            grade=grade,
            unit=unit,
            aggregation_batch=batch,
            received_date=receipt_date,
        )
        _movement(org_id, user, lot, location, MovementType.RECEIPT_IN, qty, receipt=receipt)
        record_audit(
            "inventory.receipt_created",
            actor=user,
            organisation_id=org_id,
            target_type="stock_receipt",
            target_id=str(receipt.pk),
            metadata={"reference": ref, "lot_id": str(lot.pk), "quantity": _dec(qty)},
        )
        receipt.refresh_from_db()
        return _receipt_dict(
            StockReceipt.objects.select_related(
                "warehouse", "location", "commodity", "grade", "unit"
            ).get(pk=receipt.pk)
        )


def list_receipts(user, org_id, status=None):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        qs = StockReceipt.objects.select_related(
            "warehouse", "location", "commodity", "grade", "unit"
        ).filter(organisation_id=org_id)
        if status:
            qs = qs.filter(status=status)
        return [_receipt_dict(r) for r in qs]


def get_receipt(user, org_id, receipt_id):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        r = (
            StockReceipt.objects.select_related(
                "warehouse", "location", "commodity", "grade", "unit"
            )
            .filter(organisation_id=org_id, pk=receipt_id)
            .first()
        )
        if r is None:
            raise Http404("Stock receipt not found in this organisation.")
        return _receipt_dict(r)


# --- balances / lots / movements ---------------------------------------------


def list_balances(
    user, org_id, commodity_id=None, warehouse_id=None, location_id=None, lot_id=None
):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        qs = InventoryMovement.objects.filter(organisation_id=org_id)
        if lot_id:
            qs = qs.filter(lot_id=lot_id)
        if location_id:
            qs = qs.filter(location_id=location_id)
        if warehouse_id:
            qs = qs.filter(location__warehouse_id=warehouse_id)
        if commodity_id:
            qs = qs.filter(lot__commodity_id=commodity_id)
        rows = (
            qs.values("lot_id", "location_id")
            .annotate(balance=Sum("quantity"))
            .order_by("lot_id", "location_id")
        )
        out = []
        for row in rows:
            if not row["balance"]:
                continue
            lot = (
                StockLot.objects.select_related(
                    "commodity", "grade", "unit", "aggregation_batch", "receipt"
                )
                .filter(pk=row["lot_id"])
                .first()
            )
            loc = (
                StorageLocation.objects.select_related("warehouse")
                .filter(pk=row["location_id"])
                .first()
            )
            if lot is None or loc is None:
                continue
            out.append(
                {
                    "lot_id": str(lot.pk),
                    "location_id": str(loc.pk),
                    "location_code": loc.code,
                    "warehouse_id": str(loc.warehouse_id),
                    "warehouse_code": loc.warehouse.code if loc.warehouse else None,
                    "commodity_id": str(lot.commodity_id),
                    "commodity_code": lot.commodity.code if lot.commodity else None,
                    "commodity_name": lot.commodity.name if lot.commodity else None,
                    "grade_id": str(lot.grade_id) if lot.grade_id else None,
                    "grade_name": lot.grade.name if lot.grade else None,
                    "unit_id": str(lot.unit_id),
                    "unit_code": lot.unit.code if lot.unit else None,
                    "aggregation_batch_id": str(lot.aggregation_batch_id)
                    if lot.aggregation_batch_id
                    else None,
                    "aggregation_batch_reference": lot.aggregation_batch.reference
                    if lot.aggregation_batch
                    else None,
                    "quantity_on_hand": _dec(row["balance"]),
                    "available_quantity": _dec(row["balance"]),
                }
            )
        return out


def list_lots(user, org_id, commodity_id=None):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        qs = StockLot.objects.select_related(
            "commodity", "grade", "unit", "aggregation_batch", "receipt"
        ).filter(organisation_id=org_id)
        if commodity_id:
            qs = qs.filter(commodity_id=commodity_id)
        return [_lot_dict(x) for x in qs]


def get_lot(user, org_id, lot_id):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        lot = (
            StockLot.objects.select_related(
                "commodity", "grade", "unit", "aggregation_batch", "receipt"
            )
            .filter(organisation_id=org_id, pk=lot_id)
            .first()
        )
        if lot is None:
            raise Http404("Stock lot not found in this organisation.")
        d = _lot_dict(lot)
        d["movements"] = [_movement_dict(m) for m in lot.movements.select_related("location").all()]
        return d


def list_movements(user, org_id, lot_id=None, location_id=None, movement_type=None):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        qs = InventoryMovement.objects.select_related("location", "lot").filter(
            organisation_id=org_id
        )
        if lot_id:
            qs = qs.filter(lot_id=lot_id)
        if location_id:
            qs = qs.filter(location_id=location_id)
        if movement_type:
            qs = qs.filter(movement_type=movement_type)
        return [_movement_dict(m) for m in qs]


# --- transfers / issues / adjustments ----------------------------------------


def _check_active_location(loc):
    if loc.status != RecordStatus.ACTIVE:
        raise ValidationError({"detail": "Storage location is not active."})


def create_transfer(user, org_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        mid = data.get("client_mutation_id")
        if mid:
            ex = StockTransfer.objects.filter(
                organisation_id=org_id, client_mutation_id=mid
            ).first()
            if ex:
                return _transfer_dict(ex)
        from_id, to_id, lot_id = data["from_location_id"], data["to_location_id"], data["lot_id"]
        if str(from_id) == str(to_id):
            raise ValidationError({"detail": "Transfer source and destination must differ."})
        locs = _lock_locations(org_id, [from_id, to_id])
        _check_not_frozen(org_id, [from_id, to_id])
        _check_active_location(locs[str(from_id)])
        _check_active_location(locs[str(to_id)])
        lots = _lock_lots(org_id, [lot_id])
        lot = lots[str(lot_id)]
        qty = Decimal(str(data["quantity"]))
        if qty <= 0:
            raise ValidationError({"quantity": ["Quantity must be greater than zero."]})
        if _balance(org_id, lot.pk, from_id) < qty:
            raise ValidationError({"quantity": ["Insufficient stock at the source location."]})
        ref = data.get("reference") or _gen_ref(org_id, StockTransfer, "TRF")
        if StockTransfer.objects.filter(organisation_id=org_id, reference=ref).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        t = StockTransfer.objects.create(
            organisation_id=org_id,
            reference=ref,
            lot=lot,
            from_location=locs[str(from_id)],
            to_location=locs[str(to_id)],
            quantity=qty,
            operation_date=data["operation_date"],
            notes=data.get("notes", ""),
            client_mutation_id=mid or None,
            created_by=user,
        )
        _movement(
            org_id, user, lot, locs[str(from_id)], MovementType.TRANSFER_OUT, -qty, transfer=t
        )
        _movement(org_id, user, lot, locs[str(to_id)], MovementType.TRANSFER_IN, qty, transfer=t)
        record_audit(
            "inventory.transfer_created",
            actor=user,
            organisation_id=org_id,
            target_type="stock_transfer",
            target_id=str(t.pk),
            metadata={"reference": ref},
        )
        return _transfer_dict(t)


def list_transfers(user, org_id):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        return [
            _transfer_dict(t)
            for t in StockTransfer.objects.select_related("from_location", "to_location").filter(
                organisation_id=org_id
            )
        ]


def create_issue(user, org_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        mid = data.get("client_mutation_id")
        if mid:
            ex = StockIssue.objects.filter(organisation_id=org_id, client_mutation_id=mid).first()
            if ex:
                return _issue_dict(ex)
        loc_id, lot_id = data["location_id"], data["lot_id"]
        locs = _lock_locations(org_id, [loc_id])
        _check_not_frozen(org_id, [loc_id])
        _check_active_location(locs[str(loc_id)])
        lots = _lock_lots(org_id, [lot_id])
        lot = lots[str(lot_id)]
        qty = Decimal(str(data["quantity"]))
        if qty <= 0:
            raise ValidationError({"quantity": ["Quantity must be greater than zero."]})
        if _balance(org_id, lot.pk, loc_id) < qty:
            raise ValidationError({"quantity": ["Insufficient stock at this location."]})
        ref = data.get("reference") or _gen_ref(org_id, StockIssue, "ISS")
        if StockIssue.objects.filter(organisation_id=org_id, reference=ref).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        i = StockIssue.objects.create(
            organisation_id=org_id,
            reference=ref,
            lot=lot,
            location=locs[str(loc_id)],
            quantity=qty,
            operation_date=data["operation_date"],
            destination=data.get("destination", ""),
            notes=data.get("notes", ""),
            client_mutation_id=mid or None,
            created_by=user,
        )
        _movement(org_id, user, lot, locs[str(loc_id)], MovementType.ISSUE_OUT, -qty, issue=i)
        record_audit(
            "inventory.issue_created",
            actor=user,
            organisation_id=org_id,
            target_type="stock_issue",
            target_id=str(i.pk),
            metadata={"reference": ref},
        )
        return _issue_dict(i)


def list_issues(user, org_id):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        return [
            _issue_dict(i)
            for i in StockIssue.objects.select_related("location").filter(organisation_id=org_id)
        ]


def create_adjustment(user, org_id, data):
    require_permission(user, org_id, ADJUST)
    with tenant_context(org_id, user.pk, user.email):
        mid = data.get("client_mutation_id")
        if mid:
            ex = StockAdjustment.objects.filter(
                organisation_id=org_id, client_mutation_id=mid
            ).first()
            if ex:
                return _adjustment_dict(ex)
        reason_code = data.get("reason_code")
        if reason_code not in AdjustmentReason.values:
            raise ValidationError({"reason_code": ["A valid adjustment reason is required."]})
        if reason_code == AdjustmentReason.OTHER and not (data.get("reason_text") or "").strip():
            raise ValidationError(
                {"reason_text": ["Explain the adjustment when the reason is 'other'."]}
            )
        loc_id, lot_id = data["location_id"], data["lot_id"]
        direction = data.get("direction")
        qty = Decimal(str(data["quantity"]))
        signed = data.get("signed_quantity")
        if signed is not None:
            signed = Decimal(str(signed))
            if signed == 0:
                raise ValidationError(
                    {"signed_quantity": ["Adjustment quantity must be non-zero."]}
                )
            direction = AdjustmentDirection.IN if signed > 0 else AdjustmentDirection.OUT
            qty = abs(signed)
        if direction not in (AdjustmentDirection.IN, AdjustmentDirection.OUT):
            raise ValidationError({"direction": ["Direction must be 'in' or 'out'."]})
        if qty <= 0:
            raise ValidationError({"quantity": ["Quantity must be greater than zero."]})
        locs = _lock_locations(org_id, [loc_id])
        _check_not_frozen(org_id, [loc_id])
        _check_active_location(locs[str(loc_id)])
        lots = _lock_lots(org_id, [lot_id])
        lot = lots[str(lot_id)]
        if direction == AdjustmentDirection.OUT and _balance(org_id, lot.pk, loc_id) < qty:
            raise ValidationError({"quantity": ["Adjustment would create negative stock."]})
        ref = data.get("reference") or _gen_ref(org_id, StockAdjustment, "ADJ")
        if StockAdjustment.objects.filter(organisation_id=org_id, reference=ref).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        a = StockAdjustment.objects.create(
            organisation_id=org_id,
            reference=ref,
            lot=lot,
            location=locs[str(loc_id)],
            quantity=qty,
            direction=direction,
            reason_code=reason_code,
            reason_text=data.get("reason_text", ""),
            operation_date=data["operation_date"],
            notes=data.get("notes", ""),
            client_mutation_id=mid or None,
            created_by=user,
        )
        mtype = (
            MovementType.ADJUSTMENT_IN
            if direction == AdjustmentDirection.IN
            else MovementType.ADJUSTMENT_OUT
        )
        _movement(
            org_id,
            user,
            lot,
            locs[str(loc_id)],
            mtype,
            qty if direction == AdjustmentDirection.IN else -qty,
            adjustment=a,
            reason=reason_code,
        )
        record_audit(
            "inventory.adjustment_created",
            actor=user,
            organisation_id=org_id,
            target_type="stock_adjustment",
            target_id=str(a.pk),
            metadata={"reference": ref, "reason_code": reason_code, "direction": direction},
        )
        return _adjustment_dict(a)


def list_adjustments(user, org_id):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        return [
            _adjustment_dict(a)
            for a in StockAdjustment.objects.select_related("location").filter(
                organisation_id=org_id
            )
        ]


# --- reversals ---------------------------------------------------------------


def _reversal_guard(header, data):
    reason = (data.get("reversal_reason") or data.get("reason") or "").strip()
    if not reason:
        raise ValidationError({"reversal_reason": ["A reversal reason is required."]})
    mid = data.get("client_mutation_id") or data.get("reversal_client_mutation_id")
    if header.status == HeaderStatus.REVERSED:
        if mid and header.reversal_client_mutation_id == mid:
            return reason, mid, True
        raise ValidationError({"detail": "This record has already been reversed."})
    return reason, mid, False


def _flip_reversed(user, header, reason, mid):
    header.status = HeaderStatus.REVERSED
    header.reversal_reason = reason
    header.reversed_by = user
    header.reversed_at = timezone.now()
    header.reversal_client_mutation_id = mid
    header.save(
        update_fields=[
            "status",
            "reversal_reason",
            "reversed_by",
            "reversed_at",
            "reversal_client_mutation_id",
            "updated_at",
        ]
    )


def _lock_header(model, org_id, header_id, label):
    h = model.objects.select_for_update().filter(organisation_id=org_id, pk=header_id).first()
    if h is None:
        raise Http404(f"{label} not found in this organisation.")
    return h


def reverse_receipt(user, org_id, receipt_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        peek = StockReceipt.objects.filter(organisation_id=org_id, pk=receipt_id).first()
        if peek is None:
            raise Http404("Stock receipt not found in this organisation.")
        lot_id = peek.lots.values_list("pk", flat=True).first()
        locs = _lock_locations(org_id, [peek.location_id])
        _check_not_frozen(org_id, [peek.location_id])
        _check_active_location(locs[str(peek.location_id)])
        header = _lock_header(StockReceipt, org_id, receipt_id, "Stock receipt")
        reason, mid, already = _reversal_guard(header, data)
        if already:
            return _receipt_dict(header)
        lots = _lock_lots(org_id, [lot_id])
        lot = lots[str(lot_id)]
        movements = list(InventoryMovement.objects.filter(organisation_id=org_id, lot=lot))
        if len(movements) != 1 or movements[0].movement_type != MovementType.RECEIPT_IN:
            raise ValidationError(
                {
                    "detail": (
                        "Receipt cannot be reversed: the lot has subsequent "
                        "movements. Reverse downstream movements first or post an adjustment."
                    )
                }
            )
        _movement(
            org_id,
            user,
            lot,
            locs[str(peek.location_id)],
            MovementType.REVERSAL,
            -header.quantity,
            receipt=header,
            reversal_of=movements[0],
            reason=reason,
            client_mutation_id=mid,
        )
        _flip_reversed(user, header, reason, mid)
        record_audit(
            "inventory.receipt_reversed",
            actor=user,
            organisation_id=org_id,
            target_type="stock_receipt",
            target_id=str(header.pk),
            metadata={"reference": header.reference, "reason": reason},
        )
        return _receipt_dict(header)


def reverse_transfer(user, org_id, transfer_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        peek = StockTransfer.objects.filter(organisation_id=org_id, pk=transfer_id).first()
        if peek is None:
            raise Http404("Stock transfer not found in this organisation.")
        locs = _lock_locations(org_id, [peek.from_location_id, peek.to_location_id])
        _check_not_frozen(org_id, [peek.from_location_id, peek.to_location_id])
        header = _lock_header(StockTransfer, org_id, transfer_id, "Stock transfer")
        reason, mid, already = _reversal_guard(header, data)
        if already:
            return _transfer_dict(header)
        lots = _lock_lots(org_id, [header.lot_id])
        lot = lots[str(header.lot_id)]
        pair = list(InventoryMovement.objects.filter(organisation_id=org_id, transfer=header))
        if len(pair) != 2:
            raise ValidationError(
                {"detail": "Transfer movements are incomplete; reversal is unsafe."}
            )
        pair_ids = [m.pk for m in pair]
        latest = max(m.created_at for m in pair)
        if _has_subsequent(org_id, lot.pk, latest, exclude_ids=pair_ids):
            raise ValidationError(
                {
                    "detail": (
                        "Transfer cannot be reversed: subsequent movements exist on "
                        "this lot. Reverse downstream movements first."
                    )
                }
            )
        if _balance(org_id, lot.pk, header.to_location_id) < header.quantity:
            raise ValidationError(
                {"detail": "Transfer reversal would create negative stock at the destination."}
            )
        for m in pair:
            _movement(
                org_id,
                user,
                lot,
                locs[str(m.location_id)],
                MovementType.REVERSAL,
                -m.quantity,
                transfer=header,
                reversal_of=m,
                reason=reason,
                client_mutation_id=mid,
            )
        _flip_reversed(user, header, reason, mid)
        record_audit(
            "inventory.transfer_reversed",
            actor=user,
            organisation_id=org_id,
            target_type="stock_transfer",
            target_id=str(header.pk),
            metadata={"reference": header.reference, "reason": reason},
        )
        return _transfer_dict(header)


def reverse_issue(user, org_id, issue_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        peek = StockIssue.objects.filter(organisation_id=org_id, pk=issue_id).first()
        if peek is None:
            raise Http404("Stock issue not found in this organisation.")
        locs = _lock_locations(org_id, [peek.location_id])
        _check_not_frozen(org_id, [peek.location_id])
        _check_active_location(locs[str(peek.location_id)])
        header = _lock_header(StockIssue, org_id, issue_id, "Stock issue")
        reason, mid, already = _reversal_guard(header, data)
        if already:
            return _issue_dict(header)
        lots = _lock_lots(org_id, [header.lot_id])
        lot = lots[str(header.lot_id)]
        orig = InventoryMovement.objects.filter(organisation_id=org_id, issue=header).first()
        if orig is None:
            raise ValidationError({"detail": "Issue movement not found; reversal is unsafe."})
        _movement(
            org_id,
            user,
            lot,
            locs[str(peek.location_id)],
            MovementType.REVERSAL,
            header.quantity,
            issue=header,
            reversal_of=orig,
            reason=reason,
            client_mutation_id=mid,
        )
        _flip_reversed(user, header, reason, mid)
        record_audit(
            "inventory.issue_reversed",
            actor=user,
            organisation_id=org_id,
            target_type="stock_issue",
            target_id=str(header.pk),
            metadata={"reference": header.reference, "reason": reason},
        )
        return _issue_dict(header)


def reverse_adjustment(user, org_id, adjustment_id, data):
    require_permission(user, org_id, ADJUST)
    with tenant_context(org_id, user.pk, user.email):
        peek = StockAdjustment.objects.filter(organisation_id=org_id, pk=adjustment_id).first()
        if peek is None:
            raise Http404("Stock adjustment not found in this organisation.")
        locs = _lock_locations(org_id, [peek.location_id])
        _check_not_frozen(org_id, [peek.location_id])
        _check_active_location(locs[str(peek.location_id)])
        header = _lock_header(StockAdjustment, org_id, adjustment_id, "Stock adjustment")
        reason, mid, already = _reversal_guard(header, data)
        if already:
            return _adjustment_dict(header)
        lots = _lock_lots(org_id, [header.lot_id])
        lot = lots[str(header.lot_id)]
        orig = InventoryMovement.objects.filter(organisation_id=org_id, adjustment=header).first()
        if orig is None:
            raise ValidationError({"detail": "Adjustment movement not found; reversal is unsafe."})
        if header.direction == AdjustmentDirection.IN:
            if _has_subsequent(org_id, lot.pk, orig.created_at, exclude_ids=[orig.pk]):
                raise ValidationError(
                    {
                        "detail": (
                            "Adjustment cannot be reversed: subsequent movements exist on this lot."
                        )
                    }
                )
            if _balance(org_id, lot.pk, header.location_id) < header.quantity:
                raise ValidationError(
                    {"detail": "Adjustment reversal would create negative stock."}
                )
        _movement(
            org_id,
            user,
            lot,
            locs[str(peek.location_id)],
            MovementType.REVERSAL,
            -orig.quantity,
            adjustment=header,
            reversal_of=orig,
            reason=reason,
            client_mutation_id=mid,
        )
        _flip_reversed(user, header, reason, mid)
        record_audit(
            "inventory.adjustment_reversed",
            actor=user,
            organisation_id=org_id,
            target_type="stock_adjustment",
            target_id=str(header.pk),
            metadata={"reference": header.reference, "reason": reason},
        )
        return _adjustment_dict(header)


# --- stock counts ------------------------------------------------------------


def create_count(user, org_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        loc_id = data["location_id"]
        locs = _lock_locations(org_id, [loc_id])
        loc = locs[str(loc_id)]
        _check_active_location(loc)
        if StockCount.objects.filter(
            organisation_id=org_id, location_id=loc_id, status=CountStatus.OPEN
        ).exists():
            raise ValidationError(
                {"detail": "An open stock count already exists for this location."}
            )
        ref = data.get("reference") or _gen_ref(org_id, StockCount, "CNT")
        if StockCount.objects.filter(organisation_id=org_id, reference=ref).exists():
            raise ValidationError(
                {"reference": ["This reference already exists in your organisation."]}
            )
        count = StockCount.objects.create(
            organisation_id=org_id,
            reference=ref,
            location=loc,
            warehouse=loc.warehouse,
            notes=data.get("notes", ""),
            opened_by=user,
        )
        rows = (
            InventoryMovement.objects.filter(organisation_id=org_id, location_id=loc_id)
            .values("lot_id")
            .annotate(b=Sum("quantity"))
        )
        for row in rows:
            if row["b"]:
                StockCountLine.objects.create(
                    organisation_id=org_id,
                    count=count,
                    lot_id=row["lot_id"],
                    system_quantity=row["b"],
                )
        record_audit(
            "inventory.count_opened",
            actor=user,
            organisation_id=org_id,
            target_type="stock_count",
            target_id=str(count.pk),
            metadata={"reference": ref},
        )
        return _count_dict(count)


def list_counts(user, org_id, status=None):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        qs = (
            StockCount.objects.select_related("location", "warehouse")
            .prefetch_related("lines__lot__commodity", "lines__lot__unit")
            .filter(organisation_id=org_id)
        )
        if status:
            qs = qs.filter(status=status)
        return [_count_dict(c) for c in qs]


def get_count(user, org_id, count_id):
    require_permission(user, org_id, VIEW)
    with tenant_context(org_id, user.pk, user.email):
        c = (
            StockCount.objects.select_related("location", "warehouse")
            .prefetch_related("lines__lot__commodity", "lines__lot__unit")
            .filter(organisation_id=org_id, pk=count_id)
            .first()
        )
        if c is None:
            raise Http404("Stock count not found in this organisation.")
        return _count_dict(c)


def add_count_line(user, org_id, count_id, data):
    require_permission(user, org_id, MANAGE)
    with tenant_context(org_id, user.pk, user.email):
        peek = StockCount.objects.filter(organisation_id=org_id, pk=count_id).first()
        if peek is None:
            raise Http404("Stock count not found in this organisation.")
        _lock_locations(org_id, [peek.location_id])
        count = (
            StockCount.objects.select_for_update()
            .filter(organisation_id=org_id, pk=count_id)
            .first()
        )
        if count.status != CountStatus.OPEN:
            raise ValidationError(
                {"detail": "Count lines can only be recorded while the count is open."}
            )
        lots = _lock_lots(org_id, [data["lot_id"]])
        lot = lots[str(data["lot_id"])]
        counted = Decimal(str(data["counted_quantity"]))
        if counted < 0:
            raise ValidationError({"counted_quantity": ["Counted quantity cannot be negative."]})
        line, created = StockCountLine.objects.get_or_create(
            organisation_id=org_id,
            count=count,
            lot=lot,
            defaults={"system_quantity": _balance(org_id, lot.pk, count.location_id)},
        )
        if not created:
            # Preserve frozen snapshot recorded at open.
            pass
        line.counted_quantity = counted
        line.variance_quantity = counted - line.system_quantity
        line.save(update_fields=["counted_quantity", "variance_quantity", "updated_at"])
        record_audit(
            "inventory.count_line_recorded",
            actor=user,
            organisation_id=org_id,
            target_type="stock_count_line",
            target_id=str(line.pk),
            metadata={"count_reference": count.reference, "counted_quantity": _dec(counted)},
        )
        return _count_dict(count)


def complete_count(user, org_id, count_id, data=None):
    require_permission(user, org_id, ADJUST)
    with tenant_context(org_id, user.pk, user.email):
        peek = StockCount.objects.filter(organisation_id=org_id, pk=count_id).first()
        if peek is None:
            raise Http404("Stock count not found in this organisation.")
        locs = _lock_locations(org_id, [peek.location_id])
        count = (
            StockCount.objects.select_for_update()
            .filter(organisation_id=org_id, pk=count_id)
            .first()
        )
        if count.status != CountStatus.OPEN:
            raise ValidationError({"detail": "Only an open stock count can be completed."})
        lines = list(count.lines.all())
        _lock_lots(org_id, [ln.lot_id for ln in lines])
        for ln in lines:
            current = _balance(org_id, ln.lot_id, count.location_id)
            if current != ln.system_quantity:
                raise ValidationError(
                    {
                        "detail": (
                            "System balance no longer matches the frozen count "
                            "snapshot; completion aborted and the count remains open."
                        )
                    }
                )
            if ln.counted_quantity is None:
                raise ValidationError(
                    {"detail": "All count lines must have a counted quantity before completion."}
                )
        for ln in lines:
            variance = ln.counted_quantity - ln.system_quantity
            ln.variance_quantity = variance
            ln.save(update_fields=["variance_quantity", "updated_at"])
            if variance > 0:
                _movement(
                    org_id,
                    user,
                    StockLot.objects.get(pk=ln.lot_id),
                    locs[str(count.location_id)],
                    MovementType.COUNT_IN,
                    variance,
                    count_line=ln,
                    reason="stock_count_variance",
                )
            elif variance < 0:
                _movement(
                    org_id,
                    user,
                    StockLot.objects.get(pk=ln.lot_id),
                    locs[str(count.location_id)],
                    MovementType.COUNT_OUT,
                    variance,
                    count_line=ln,
                    reason="stock_count_variance",
                )
        count.status = CountStatus.COMPLETED
        count.completed_by = user
        count.completed_at = timezone.now()
        count.save(update_fields=["status", "completed_by", "completed_at", "updated_at"])
        record_audit(
            "inventory.count_completed",
            actor=user,
            organisation_id=org_id,
            target_type="stock_count",
            target_id=str(count.pk),
            metadata={"reference": count.reference},
        )
        return _count_dict(count)


def cancel_count(user, org_id, count_id, data):
    require_permission(user, org_id, ADJUST)
    with tenant_context(org_id, user.pk, user.email):
        reason = (data.get("cancellation_reason") or data.get("reason") or "").strip()
        if not reason:
            raise ValidationError({"cancellation_reason": ["A cancellation reason is required."]})
        peek = StockCount.objects.filter(organisation_id=org_id, pk=count_id).first()
        if peek is None:
            raise Http404("Stock count not found in this organisation.")
        _lock_locations(org_id, [peek.location_id])
        count = (
            StockCount.objects.select_for_update()
            .filter(organisation_id=org_id, pk=count_id)
            .first()
        )
        if count.status != CountStatus.OPEN:
            raise ValidationError({"detail": "Only an open stock count can be cancelled."})
        count.status = CountStatus.CANCELLED
        count.cancellation_reason = reason
        count.cancelled_by = user
        count.cancelled_at = timezone.now()
        count.save(
            update_fields=[
                "status",
                "cancellation_reason",
                "cancelled_by",
                "cancelled_at",
                "updated_at",
            ]
        )
        record_audit(
            "inventory.count_cancelled",
            actor=user,
            organisation_id=org_id,
            target_type="stock_count",
            target_id=str(count.pk),
            metadata={"reference": count.reference, "reason": reason},
        )
        return _count_dict(count)
