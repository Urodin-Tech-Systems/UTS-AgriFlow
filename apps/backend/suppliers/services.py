"""Producer/supplier and production services (Phase 2).

Every operation verifies active membership and the relevant permission
server-side (``organizations.services.require_permission``), then runs
inside transaction-local ``tenant_context`` so PostgreSQL RLS enforces
the same boundary. Global catalogue rows are looked up inside the
tenant context and referenced by id only.
"""

from django.http import Http404
from rest_framework.exceptions import ValidationError

from commodities.models import Commodity, CommodityGrade, MeasurementUnit
from core.audit import record_audit
from core.tenancy import tenant_context
from organizations.services import require_permission
from suppliers.models import (
    Producer,
    ProducerCommodity,
    ProducerStatus,
    ProductionLocation,
    ProductionRecord,
    ProductionRecordStatus,
)

VIEW = "producer.view"
MANAGE = "producer.manage"
PROD_VIEW = "production.view"
PROD_MANAGE = "production.manage"


def _dec(value):
    return str(value) if value is not None else None


def _producer_dict(p, commodities=None):
    return {
        "id": str(p.pk),
        "organisation_id": str(p.organisation_id),
        "kind": p.kind,
        "display_name": p.display_name,
        "contact_person": p.contact_person,
        "phone": p.phone,
        "email": p.email,
        "region": p.region,
        "district": p.district,
        "address_line": p.address_line,
        "status": p.status,
        "is_public_profile": p.is_public_profile,
        "notes": p.notes,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        "commodities": commodities or [],
    }


def _link_dict(link):
    return {
        "id": str(link.pk),
        "producer_id": str(link.producer_id),
        "commodity_id": str(link.commodity_id),
        "commodity_name": link.commodity.name if link.commodity else None,
        "commodity_code": link.commodity.code if link.commodity else None,
        "grade_id": str(link.grade_id) if link.grade_id else None,
        "grade_name": link.grade.name if link.grade else None,
        "is_primary": link.is_primary,
    }


def _with_links(p):
    links = list(
        p.commodities_supplied.select_related("commodity", "grade").order_by("-is_primary")
    )
    return _producer_dict(p, [_link_dict(link) for link in links])


def _location_dict(loc):
    return {
        "id": str(loc.pk),
        "organisation_id": str(loc.organisation_id),
        "producer_id": str(loc.producer_id),
        "name": loc.name,
        "region": loc.region,
        "district": loc.district,
        "latitude": _dec(loc.latitude),
        "longitude": _dec(loc.longitude),
        "size_hectares": _dec(loc.size_hectares),
        "notes": loc.notes,
        "created_at": loc.created_at.isoformat() if loc.created_at else None,
    }


def _record_dict(r):
    return {
        "id": str(r.pk),
        "organisation_id": str(r.organisation_id),
        "producer_id": str(r.producer_id),
        "producer_name": r.producer.display_name if r.producer else None,
        "commodity_id": str(r.commodity_id),
        "commodity_name": r.commodity.name if r.commodity else None,
        "location_id": str(r.location_id) if r.location_id else None,
        "location_name": r.location.name if r.location else None,
        "season": r.season,
        "estimated_quantity": _dec(r.estimated_quantity),
        "unit_id": str(r.unit_id),
        "unit_code": r.unit.code if r.unit else None,
        "planted_area_hectares": _dec(r.planted_area_hectares),
        "planting_date": r.planting_date.isoformat() if r.planting_date else None,
        "expected_harvest_date": r.expected_harvest_date.isoformat()
        if r.expected_harvest_date
        else None,
        "status": r.status,
        "notes": r.notes,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


def _get_producer(org_id, producer_id):
    producer = Producer.objects.filter(organisation_id=org_id, pk=producer_id).first()
    if producer is None:
        raise Http404("Producer not found in this organisation.")
    return producer


def _get_location(org_id, producer_id, location_id):
    loc = ProductionLocation.objects.filter(
        organisation_id=org_id, producer_id=producer_id, pk=location_id
    ).first()
    if loc is None:
        raise Http404("Production location not found for this producer.")
    return loc


# --- Producers -----------------------------------------------------------


def list_producers(user, organisation_id, search="", kind=None, status=None):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        qs = Producer.objects.filter(organisation_id=organisation_id)
        if kind:
            qs = qs.filter(kind=kind)
        if status:
            qs = qs.filter(status=status)
        if search:
            qs = qs.filter(display_name__icontains=search)
        return [_with_links(p) for p in qs]


def create_producer(user, organisation_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer = Producer.objects.create(organisation_id=organisation_id, created_by=user, **data)
        record_audit(
            "producer.created",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer.pk),
            metadata={"kind": producer.kind},
        )
        return _with_links(producer)


def get_producer(user, organisation_id, producer_id):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        return _with_links(_get_producer(organisation_id, producer_id))


def update_producer(user, organisation_id, producer_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer = _get_producer(organisation_id, producer_id)
        for field, value in data.items():
            setattr(producer, field, value)
        # Archiving via PATCH must match the dedicated archive operation:
        # an archived producer is never publicly visible.
        if producer.status == ProducerStatus.ARCHIVED:
            producer.is_public_profile = False
        producer.save()
        record_audit(
            "producer.updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer.pk),
            metadata={"fields": sorted(data.keys())},
        )
        return _with_links(producer)


def archive_producer(user, organisation_id, producer_id):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer = _get_producer(organisation_id, producer_id)
        producer.status = ProducerStatus.ARCHIVED
        producer.is_public_profile = False
        producer.save(update_fields=["status", "is_public_profile", "updated_at"])
        record_audit(
            "producer.archived",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer.pk),
        )
        return _with_links(producer)


# --- Producer commodity links --------------------------------------------


def add_producer_commodity(
    user, organisation_id, producer_id, commodity_id, grade_id=None, is_primary=False
):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer = _get_producer(organisation_id, producer_id)
        if producer.status == ProducerStatus.ARCHIVED:
            raise ValidationError({"detail": "Archived producers cannot be modified."})
        commodity = Commodity.objects.filter(pk=commodity_id, is_active=True).first()
        if commodity is None:
            raise ValidationError({"commodity_id": ["Unknown or inactive commodity."]})
        grade = None
        if grade_id:
            grade = CommodityGrade.objects.filter(pk=grade_id, is_active=True).first()
            if grade is None:
                raise ValidationError({"grade_id": ["Unknown or inactive grade."]})
        if ProducerCommodity.objects.filter(
            organisation_id=organisation_id, producer=producer, commodity=commodity
        ).exists():
            raise ValidationError({"commodity_id": ["This commodity is already linked."]})
        link = ProducerCommodity.objects.create(
            organisation_id=organisation_id,
            producer=producer,
            commodity=commodity,
            grade=grade,
            is_primary=is_primary,
        )
        record_audit(
            "producer.commodity_linked",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer.pk),
            metadata={"commodity_code": commodity.code},
        )
        return _link_dict(
            ProducerCommodity.objects.select_related("commodity", "grade").get(pk=link.pk)
        )


def remove_producer_commodity(user, organisation_id, producer_id, link_id):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer = _get_producer(organisation_id, producer_id)
        deleted, _ = ProducerCommodity.objects.filter(
            organisation_id=organisation_id, producer=producer, pk=link_id
        ).delete()
        if not deleted:
            raise Http404("Commodity link not found for this producer.")
        record_audit(
            "producer.commodity_unlinked",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer.pk),
        )


# --- Production locations -------------------------------------------------


def list_locations(user, organisation_id, producer_id):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        _get_producer(organisation_id, producer_id)
        locs = ProductionLocation.objects.filter(
            organisation_id=organisation_id, producer_id=producer_id
        )
        return [_location_dict(loc) for loc in locs]


def create_location(user, organisation_id, producer_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer = _get_producer(organisation_id, producer_id)
        if ProductionLocation.objects.filter(
            organisation_id=organisation_id, producer=producer, name=data["name"]
        ).exists():
            raise ValidationError(
                {"name": ["A location with this name already exists for this producer."]}
            )
        loc = ProductionLocation.objects.create(
            organisation_id=organisation_id, producer=producer, **data
        )
        record_audit(
            "producer.location_created",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer.pk),
            metadata={"location_name": loc.name},
        )
        return _location_dict(loc)


def get_location(user, organisation_id, producer_id, location_id):
    require_permission(user, organisation_id, VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        _get_producer(organisation_id, producer_id)
        return _location_dict(_get_location(organisation_id, producer_id, location_id))


def update_location(user, organisation_id, producer_id, location_id, data):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        _get_producer(organisation_id, producer_id)
        loc = _get_location(organisation_id, producer_id, location_id)
        for field, value in data.items():
            setattr(loc, field, value)
        loc.save()
        record_audit(
            "producer.location_updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer_id),
        )
        return _location_dict(loc)


def delete_location(user, organisation_id, producer_id, location_id):
    require_permission(user, organisation_id, MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        _get_producer(organisation_id, producer_id)
        loc = _get_location(organisation_id, producer_id, location_id)
        if loc.production_records.exists():
            raise ValidationError(
                {"detail": "Location has production records and cannot be deleted."}
            )
        loc.delete()
        record_audit(
            "producer.location_deleted",
            actor=user,
            organisation_id=organisation_id,
            target_type="producer",
            target_id=str(producer_id),
        )


# --- Production records ----------------------------------------------------


def _validate_record_refs(organisation_id, data, base=None):
    """Resolve and validate cross-references inside the tenant context."""
    merged = dict(base or {})
    merged.update({k: v for k, v in data.items() if v is not None or k == "location_id"})
    producer_id = merged.get("producer_id")
    producer = Producer.objects.filter(organisation_id=organisation_id, pk=producer_id).first()
    if producer is None:
        raise ValidationError({"producer_id": ["Unknown producer in this organisation."]})
    commodity = Commodity.objects.filter(pk=merged.get("commodity_id"), is_active=True).first()
    if commodity is None:
        raise ValidationError({"commodity_id": ["Unknown or inactive commodity."]})
    unit = MeasurementUnit.objects.filter(pk=merged.get("unit_id"), is_active=True).first()
    if unit is None:
        raise ValidationError({"unit_id": ["Unknown or inactive unit."]})
    location = None
    if merged.get("location_id"):
        location = ProductionLocation.objects.filter(
            organisation_id=organisation_id, producer=producer, pk=merged["location_id"]
        ).first()
        if location is None:
            raise ValidationError({"location_id": ["Location does not belong to this producer."]})
    planting = merged.get("planting_date")
    harvest = merged.get("expected_harvest_date")
    if planting and harvest and harvest < planting:
        raise ValidationError(
            {"expected_harvest_date": ["Expected harvest must not be before planting."]}
        )
    return producer, commodity, unit, location


def list_production_records(user, organisation_id, producer_id=None, season=None):
    require_permission(user, organisation_id, PROD_VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        qs = (
            ProductionRecord.objects.select_related("producer", "commodity", "location", "unit")
            .filter(organisation_id=organisation_id)
            .exclude(status=ProductionRecordStatus.ARCHIVED)
        )
        if producer_id:
            qs = qs.filter(producer_id=producer_id)
        if season:
            qs = qs.filter(season=season)
        return [_record_dict(r) for r in qs]


def create_production_record(user, organisation_id, data):
    require_permission(user, organisation_id, PROD_MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        producer, commodity, unit, location = _validate_record_refs(organisation_id, data)
        record = ProductionRecord.objects.create(
            organisation_id=organisation_id,
            producer=producer,
            commodity=commodity,
            unit=unit,
            location=location,
            season=data["season"],
            estimated_quantity=data["estimated_quantity"],
            planted_area_hectares=data.get("planted_area_hectares"),
            planting_date=data.get("planting_date"),
            expected_harvest_date=data.get("expected_harvest_date"),
            notes=data.get("notes", ""),
        )
        record_audit(
            "production.created",
            actor=user,
            organisation_id=organisation_id,
            target_type="production_record",
            target_id=str(record.pk),
            metadata={"season": record.season, "commodity_code": commodity.code},
        )
        return _record_dict(
            ProductionRecord.objects.select_related(
                "producer", "commodity", "location", "unit"
            ).get(pk=record.pk)
        )


def _get_record(organisation_id, record_id):
    record = (
        ProductionRecord.objects.select_related("producer", "commodity", "location", "unit")
        .filter(organisation_id=organisation_id, pk=record_id)
        .first()
    )
    if record is None:
        raise Http404("Production record not found in this organisation.")
    return record


def get_production_record(user, organisation_id, record_id):
    require_permission(user, organisation_id, PROD_VIEW)
    with tenant_context(organisation_id, user.pk, user.email):
        return _record_dict(_get_record(organisation_id, record_id))


def update_production_record(user, organisation_id, record_id, data):
    require_permission(user, organisation_id, PROD_MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        record = _get_record(organisation_id, record_id)
        base = {
            "producer_id": record.producer_id,
            "commodity_id": record.commodity_id,
            "unit_id": record.unit_id,
            "location_id": record.location_id,
            "planting_date": record.planting_date,
            "expected_harvest_date": record.expected_harvest_date,
        }
        if any(
            k in data
            for k in (
                "producer_id",
                "commodity_id",
                "unit_id",
                "location_id",
                "planting_date",
                "expected_harvest_date",
            )
        ):
            producer, commodity, unit, location = _validate_record_refs(
                organisation_id, data, base=base
            )
            record.producer, record.commodity, record.unit, record.location = (
                producer,
                commodity,
                unit,
                location,
            )
        for field in (
            "season",
            "estimated_quantity",
            "planted_area_hectares",
            "planting_date",
            "expected_harvest_date",
            "status",
            "notes",
        ):
            if field in data:
                setattr(record, field, data[field])
        record.save()
        record_audit(
            "production.updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="production_record",
            target_id=str(record.pk),
        )
        return _record_dict(_get_record(organisation_id, record_id))


def archive_production_record(user, organisation_id, record_id):
    require_permission(user, organisation_id, PROD_MANAGE)
    with tenant_context(organisation_id, user.pk, user.email):
        record = _get_record(organisation_id, record_id)
        record.status = ProductionRecordStatus.ARCHIVED
        record.save(update_fields=["status", "updated_at"])
        record_audit(
            "production.archived",
            actor=user,
            organisation_id=organisation_id,
            target_type="production_record",
            target_id=str(record.pk),
        )
        return _record_dict(record)
