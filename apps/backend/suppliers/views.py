from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from suppliers import services
from suppliers.serializers import (
    ProducerCommoditySerializer,
    ProducerCreateSerializer,
    ProducerUpdateSerializer,
    ProductionLocationSerializer,
    ProductionLocationUpdateSerializer,
    ProductionRecordSerializer,
    ProductionRecordUpdateSerializer,
)


@extend_schema(
    request=ProducerCreateSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def producer_list_create(request, organisation_id):
    if request.method == "POST":
        serializer = ProducerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_producer(request.user, organisation_id, serializer.validated_data),
            status=status.HTTP_201_CREATED,
        )
    return Response(
        services.list_producers(
            request.user,
            organisation_id,
            search=(request.query_params.get("search") or "").strip(),
            kind=request.query_params.get("kind") or None,
            status=request.query_params.get("status") or None,
        )
    )


@extend_schema(request=ProducerUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def producer_detail(request, organisation_id, producer_id):
    if request.method == "PATCH":
        serializer = ProducerUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.update_producer(
                request.user, organisation_id, producer_id, serializer.validated_data
            )
        )
    if request.method == "DELETE":
        return Response(services.archive_producer(request.user, organisation_id, producer_id))
    return Response(services.get_producer(request.user, organisation_id, producer_id))


@extend_schema(request=ProducerCommoditySerializer, responses={201: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def producer_commodity_create(request, organisation_id, producer_id):
    serializer = ProducerCommoditySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        services.add_producer_commodity(
            request.user, organisation_id, producer_id, **serializer.validated_data
        ),
        status=status.HTTP_201_CREATED,
    )


@extend_schema(responses={204: None})
@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def producer_commodity_delete(request, organisation_id, producer_id, link_id):
    services.remove_producer_commodity(request.user, organisation_id, producer_id, link_id)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    request=ProductionLocationSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def location_list_create(request, organisation_id, producer_id):
    if request.method == "POST":
        serializer = ProductionLocationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_location(
                request.user, organisation_id, producer_id, serializer.validated_data
            ),
            status=status.HTTP_201_CREATED,
        )
    return Response(services.list_locations(request.user, organisation_id, producer_id))


@extend_schema(request=ProductionLocationUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def location_detail(request, organisation_id, producer_id, location_id):
    if request.method == "PATCH":
        serializer = ProductionLocationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.update_location(
                request.user, organisation_id, producer_id, location_id, serializer.validated_data
            )
        )
    if request.method == "DELETE":
        services.delete_location(request.user, organisation_id, producer_id, location_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(services.get_location(request.user, organisation_id, producer_id, location_id))


@extend_schema(
    request=ProductionRecordSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def production_record_list_create(request, organisation_id):
    if request.method == "POST":
        serializer = ProductionRecordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_production_record(
                request.user, organisation_id, serializer.validated_data
            ),
            status=status.HTTP_201_CREATED,
        )
    return Response(
        services.list_production_records(
            request.user,
            organisation_id,
            producer_id=request.query_params.get("producer_id") or None,
            season=request.query_params.get("season") or None,
        )
    )


@extend_schema(request=ProductionRecordUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def production_record_detail(request, organisation_id, record_id):
    if request.method == "PATCH":
        serializer = ProductionRecordUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.update_production_record(
                request.user, organisation_id, record_id, serializer.validated_data
            )
        )
    if request.method == "DELETE":
        return Response(
            services.archive_production_record(request.user, organisation_id, record_id)
        )
    return Response(services.get_production_record(request.user, organisation_id, record_id))
