from django.http import Http404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from commodities import services


def _active_org_id(request):
    # Server-side session only; set by the verified switch-organisation flow.
    return request.session.get("active_org_id")


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def category_list(request):
    return Response(services.list_categories(request.user, _active_org_id(request)))


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def commodity_list(request):
    return Response(
        services.list_commodities(
            request.user,
            _active_org_id(request),
            category_id=request.query_params.get("category_id") or None,
            search=(request.query_params.get("search") or "").strip(),
        )
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def commodity_detail(request, commodity_id):
    result = services.get_commodity(request.user, _active_org_id(request), commodity_id)
    if result is None:
        raise Http404("Commodity not found.")
    return Response(result)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def unit_list(request):
    return Response(services.list_units(request.user, _active_org_id(request)))


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def grade_list(request):
    return Response(services.list_grades(request.user, _active_org_id(request)))


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def quality_attribute_list(request):
    return Response(
        services.list_quality_attributes(
            request.user,
            _active_org_id(request),
            commodity_id=request.query_params.get("commodity_id") or None,
        )
    )
