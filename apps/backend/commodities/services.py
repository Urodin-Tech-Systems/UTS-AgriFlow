"""Global catalogue reads.

Catalogue tables are platform-owned (no tenant column) and SELECT-only
for the runtime role. Access requires the ``catalogue.view`` permission
checked against the caller's *active* organisation (verified server-side
from the session), so the catalogue is never exposed to anonymous,
organisation-less accounts, or roles without that permission.
"""

from rest_framework.exceptions import PermissionDenied

from commodities.models import (
    Commodity,
    CommodityCategory,
    CommodityGrade,
    MeasurementUnit,
    QualityAttribute,
)
from core.tenancy import user_context
from organizations.services import require_permission


def require_catalogue_access(user, organisation_id):
    """Enforce ``catalogue.view`` in the user's active organisation.

    ``organisation_id`` must come from the server-side session
    (set only after verified membership), never from a client-supplied
    value. Missing context, stale/suspended organisations and roles
    without the permission are all denied.
    """
    if not organisation_id:
        raise PermissionDenied(
            "Select an active organisation before viewing the catalogue."
        )
    require_permission(user, organisation_id, "catalogue.view")


def _category(row):
    return {
        "id": str(row.pk),
        "name": row.name,
        "slug": row.slug,
        "description": row.description,
        "sort_order": row.sort_order,
        "is_active": row.is_active,
    }


def _commodity(row):
    return {
        "id": str(row.pk),
        "category_id": str(row.category_id),
        "category_name": row.category.name if row.category else None,
        "code": row.code,
        "name": row.name,
        "description": row.description,
        "sort_order": row.sort_order,
        "is_active": row.is_active,
    }


def _unit(row):
    return {
        "id": str(row.pk),
        "code": row.code,
        "name": row.name,
        "symbol": row.symbol,
        "dimension": row.dimension,
        "is_active": row.is_active,
    }


def _grade(row):
    return {
        "id": str(row.pk),
        "code": row.code,
        "name": row.name,
        "description": row.description,
        "sort_order": row.sort_order,
        "is_active": row.is_active,
    }


def _attribute(row):
    return {
        "id": str(row.pk),
        "code": row.code,
        "name": row.name,
        "unit": row.unit,
        "description": row.description,
        "is_active": row.is_active,
    }


def list_categories(user, organisation_id):
    require_catalogue_access(user, organisation_id)
    with user_context(user.pk, user.email):
        return [_category(r) for r in CommodityCategory.objects.filter(is_active=True)]


def list_commodities(user, organisation_id, category_id=None, search=""):
    require_catalogue_access(user, organisation_id)
    with user_context(user.pk, user.email):
        qs = Commodity.objects.select_related("category").filter(is_active=True)
        if category_id:
            qs = qs.filter(category_id=category_id)
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        return [_commodity(r) for r in qs.distinct()]


def get_commodity(user, organisation_id, commodity_id):
    require_catalogue_access(user, organisation_id)
    with user_context(user.pk, user.email):
        row = (
            Commodity.objects.select_related("category")
            .filter(pk=commodity_id, is_active=True)
            .first()
        )
        if row is None:
            return None
        result = _commodity(row)
        result["quality_attributes"] = [
            {**_attribute(link.quality_attribute), "is_required": link.is_required}
            for link in row.quality_attributes.select_related("quality_attribute").filter(
                quality_attribute__is_active=True
            )
        ]
        result["unit_conversions"] = [
            {
                "from_unit": c.from_unit.code,
                "to_unit": c.to_unit.code,
                "factor": str(c.factor),
            }
            for c in row.unit_conversions.select_related("from_unit", "to_unit")
        ]
    return result


def list_units(user, organisation_id):
    require_catalogue_access(user, organisation_id)
    with user_context(user.pk, user.email):
        return [_unit(r) for r in MeasurementUnit.objects.filter(is_active=True)]


def list_grades(user, organisation_id):
    require_catalogue_access(user, organisation_id)
    with user_context(user.pk, user.email):
        return [_grade(r) for r in CommodityGrade.objects.filter(is_active=True)]


def list_quality_attributes(user, organisation_id, commodity_id=None):
    require_catalogue_access(user, organisation_id)
    with user_context(user.pk, user.email):
        qs = QualityAttribute.objects.filter(is_active=True)
        if commodity_id:
            qs = qs.filter(commodities__commodity_id=commodity_id)
        return [_attribute(r) for r in qs.distinct()]
