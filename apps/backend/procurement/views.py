from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from procurement import services
from procurement.serializers import (
    DeliveryCreateSerializer,
    DeliveryUpdateSerializer,
    RequirementCreateSerializer,
    RequirementLineSerializer,
    RequirementUpdateSerializer,
    SourcingCreateSerializer,
    SourcingUpdateSerializer,
    TransitionSerializer,
)


@extend_schema(
    request=RequirementCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def requirement_list_create(request, organisation_id):
    if request.method == "POST":
        serializer = RequirementCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_requirement(request.user, organisation_id, serializer.validated_data),
            status=status.HTTP_201_CREATED,
        )
    return Response(
        services.list_requirements(
            request.user,
            organisation_id,
            status=request.query_params.get("status") or None,
            search=(request.query_params.get("search") or "").strip(),
        )
    )


@extend_schema(request=RequirementUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def requirement_detail(request, organisation_id, requirement_id):
    if request.method == "PATCH":
        serializer = RequirementUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.update_requirement(
                request.user, organisation_id, requirement_id, serializer.validated_data
            )
        )
    return Response(services.get_requirement(request.user, organisation_id, requirement_id))


@extend_schema(request=TransitionSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def requirement_transition(request, organisation_id, requirement_id):
    serializer = TransitionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        services.transition_requirement(
            request.user, organisation_id, requirement_id, serializer.validated_data["status"]
        )
    )


@extend_schema(request=RequirementLineSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def requirement_line_create(request, organisation_id, requirement_id):
    serializer = RequirementLineSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        services.add_requirement_line(
            request.user, organisation_id, requirement_id, serializer.validated_data
        ),
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    request=SourcingCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def sourcing_list_create(request, organisation_id, requirement_id):
    if request.method == "POST":
        serializer = SourcingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_sourcing(
                request.user, organisation_id, requirement_id, serializer.validated_data
            ),
            status=status.HTTP_201_CREATED,
        )
    return Response(
        services.list_sourcing(
            request.user,
            organisation_id,
            requirement_id,
            line_id=request.query_params.get("requirement_line_id") or None,
        )
    )


@extend_schema(request=SourcingUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def sourcing_update(request, organisation_id, record_id):
    serializer = SourcingUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        services.update_sourcing(
            request.user, organisation_id, record_id, serializer.validated_data
        )
    )


@extend_schema(
    request=DeliveryCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def delivery_list_create(request, organisation_id, requirement_id):
    if request.method == "POST":
        serializer = DeliveryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_delivery(
                request.user, organisation_id, requirement_id, serializer.validated_data
            ),
            status=status.HTTP_201_CREATED,
        )
    return Response(
        services.list_deliveries(
            request.user,
            organisation_id,
            requirement_id,
            line_id=request.query_params.get("requirement_line_id") or None,
        )
    )


@extend_schema(request=DeliveryUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def delivery_update(request, organisation_id, delivery_id):
    serializer = DeliveryUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        services.update_delivery(
            request.user, organisation_id, delivery_id, serializer.validated_data
        )
    )
