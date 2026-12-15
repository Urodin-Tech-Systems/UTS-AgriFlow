from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from aggregation import services
from aggregation.serializers import (
    BatchCreateSerializer,
    BatchTransitionSerializer,
    BatchUpdateSerializer,
    CollectionCreateSerializer,
)


@extend_schema(
    request=BatchCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def batch_list_create(request, organisation_id):
    if request.method == "POST":
        serializer = BatchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_batch(request.user, organisation_id, serializer.validated_data),
            status=status.HTTP_201_CREATED,
        )
    return Response(
        services.list_batches(
            request.user,
            organisation_id,
            status=request.query_params.get("status") or None,
            commodity_id=request.query_params.get("commodity_id") or None,
            search=(request.query_params.get("search") or "").strip(),
        )
    )


@extend_schema(request=BatchUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def batch_detail(request, organisation_id, batch_id):
    if request.method == "PATCH":
        serializer = BatchUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.update_batch(
                request.user, organisation_id, batch_id, serializer.validated_data
            )
        )
    return Response(services.get_batch(request.user, organisation_id, batch_id))


@extend_schema(request=BatchTransitionSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def batch_transition(request, organisation_id, batch_id):
    serializer = BatchTransitionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        services.transition_batch(
            request.user, organisation_id, batch_id, serializer.validated_data["status"]
        )
    )


@extend_schema(
    request=CollectionCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def collection_list_create(request, organisation_id, batch_id):
    if request.method == "POST":
        serializer = CollectionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.create_collection(
                request.user, organisation_id, batch_id, serializer.validated_data
            ),
            status=status.HTTP_201_CREATED,
        )
    return Response(services.list_collections(request.user, organisation_id, batch_id))
