"""Global catalogue reads.

Catalogue tables are platform-owned (no tenant column) and SELECT-only
for the runtime role. Access still requires an authenticated user with
at least one active membership in an active organisation, so the
catalogue is never exposed to anonymous or organisation-less accounts.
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
from organizations.models import Membership, MembershipStatus, OrganisationStatus


def require_catalogue_access(user):
    with user_context(user.pk, user.email):
        member = (
            Membership.objects.select_related("organisation")
            .filter(user=user, status=MembershipStatus.ACTIVE)
            .first()
        )
    if member is None or member.organisation.status != OrganisationStatus.ACTIVE:
        raise PermissionDenied("You must belong to an active organisation to view the catalogue.")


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


def list_categories(user):
    require_catalogue_access(user)
    with user_context(user.pk, user.email):
        return [_category(r) for r in CommodityCategory.objects.filter(is_active=True)]


def list_commodities(user, category_id=None, search=""):
    require_catalogue_access(user)
    with user_context(user.pk, user.email):
        qs = Commodity.objects.select_related("category").filter(is_active=True)
        if category_id:
            qs = qs.filter(category_id=category_id)
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        return [_commodity(r) for r in qs.distinct()]


def get_commodity(user, commodity_id):
    require_catalogue_access(user)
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


def list_units(user):
    require_catalogue_access(user)
    with user_context(user.pk, user.email):
        return [_unit(r) for r in MeasurementUnit.objects.filter(is_active=True)]


def list_grades(user):
    require_catalogue_access(user)
    with user_context(user.pk, user.email):
        return [_grade(r) for r in CommodityGrade.objects.filter(is_active=True)]


def list_quality_attributes(user, commodity_id=None):
    require_catalogue_access(user)
    with user_context(user.pk, user.email):
        qs = QualityAttribute.objects.filter(is_active=True)
        if commodity_id:
            qs = qs.filter(commodities__commodity_id=commodity_id)
        return [_attribute(r) for r in qs.distinct()]
