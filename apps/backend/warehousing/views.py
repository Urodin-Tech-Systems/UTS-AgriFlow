from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from warehousing import services
from warehousing.serializers import (
    AdjustmentCreateSerializer,
    CountCancelSerializer,
    CountCompleteSerializer,
    CountCreateSerializer,
    CountLineSerializer,
    IssueCreateSerializer,
    LocationCreateSerializer,
    LocationUpdateSerializer,
    ReceiptCreateSerializer,
    ReversalSerializer,
    TransferCreateSerializer,
    WarehouseCreateSerializer,
    WarehouseUpdateSerializer,
)


def _created(fn, request, serializer_cls, *args):
    ser = serializer_cls(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(fn(ser.validated_data), status=status.HTTP_201_CREATED)


@extend_schema(
    request=WarehouseCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def warehouse_list_create(request, organisation_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_warehouse(request.user, organisation_id, d),
            request,
            WarehouseCreateSerializer,
        )
    return Response(
        services.list_warehouses(
            request.user,
            organisation_id,
            status=request.query_params.get("status") or None,
            search=(request.query_params.get("search") or "").strip(),
        )
    )


@extend_schema(request=WarehouseUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def warehouse_detail(request, organisation_id, warehouse_id):
    if request.method == "PATCH":
        ser = WarehouseUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return Response(
            services.update_warehouse(
                request.user, organisation_id, warehouse_id, ser.validated_data
            )
        )
    return Response(services.get_warehouse(request.user, organisation_id, warehouse_id))


@extend_schema(
    request=LocationCreateSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def location_list_create(request, organisation_id, warehouse_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_location(request.user, organisation_id, warehouse_id, d),
            request,
            LocationCreateSerializer,
        )
    return Response(services.list_locations(request.user, organisation_id, warehouse_id))


@extend_schema(request=LocationUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def location_update(request, organisation_id, location_id):
    ser = LocationUpdateSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.update_location(request.user, organisation_id, location_id, ser.validated_data)
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def eligible_sources(request, organisation_id):
    return Response(services.list_eligible_sources(request.user, organisation_id))


@extend_schema(
    request=ReceiptCreateSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def receipt_list_create(request, organisation_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_receipt(request.user, organisation_id, d),
            request,
            ReceiptCreateSerializer,
        )
    return Response(
        services.list_receipts(
            request.user, organisation_id, status=request.query_params.get("status") or None
        )
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def receipt_detail(request, organisation_id, receipt_id):
    return Response(services.get_receipt(request.user, organisation_id, receipt_id))


@extend_schema(request=ReversalSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def receipt_reversal(request, organisation_id, receipt_id):
    ser = ReversalSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.reverse_receipt(request.user, organisation_id, receipt_id, ser.validated_data)
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def balance_list(request, organisation_id):
    return Response(
        services.list_balances(
            request.user,
            organisation_id,
            commodity_id=request.query_params.get("commodity_id") or None,
            warehouse_id=request.query_params.get("warehouse_id") or None,
            location_id=request.query_params.get("location_id") or None,
            lot_id=request.query_params.get("lot_id") or None,
        )
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lot_list(request, organisation_id):
    return Response(
        services.list_lots(
            request.user,
            organisation_id,
            commodity_id=request.query_params.get("commodity_id") or None,
        )
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lot_detail(request, organisation_id, lot_id):
    return Response(services.get_lot(request.user, organisation_id, lot_id))


@extend_schema(
    request=TransferCreateSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def transfer_list_create(request, organisation_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_transfer(request.user, organisation_id, d),
            request,
            TransferCreateSerializer,
        )
    return Response(services.list_transfers(request.user, organisation_id))


@extend_schema(request=ReversalSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def transfer_reversal(request, organisation_id, transfer_id):
    ser = ReversalSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.reverse_transfer(request.user, organisation_id, transfer_id, ser.validated_data)
    )


@extend_schema(
    request=IssueCreateSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def issue_list_create(request, organisation_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_issue(request.user, organisation_id, d),
            request,
            IssueCreateSerializer,
        )
    return Response(services.list_issues(request.user, organisation_id))


@extend_schema(request=ReversalSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def issue_reversal(request, organisation_id, issue_id):
    ser = ReversalSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.reverse_issue(request.user, organisation_id, issue_id, ser.validated_data)
    )


@extend_schema(
    request=AdjustmentCreateSerializer,
    responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def adjustment_list_create(request, organisation_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_adjustment(request.user, organisation_id, d),
            request,
            AdjustmentCreateSerializer,
        )
    return Response(services.list_adjustments(request.user, organisation_id))


@extend_schema(request=ReversalSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def adjustment_reversal(request, organisation_id, adjustment_id):
    ser = ReversalSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.reverse_adjustment(
            request.user, organisation_id, adjustment_id, ser.validated_data
        )
    )


@extend_schema(
    request=CountCreateSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def count_list_create(request, organisation_id):
    if request.method == "POST":
        return _created(
            lambda d: services.create_count(request.user, organisation_id, d),
            request,
            CountCreateSerializer,
        )
    return Response(
        services.list_counts(
            request.user, organisation_id, status=request.query_params.get("status") or None
        )
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def count_detail(request, organisation_id, count_id):
    return Response(services.get_count(request.user, organisation_id, count_id))


@extend_schema(request=CountLineSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def count_line_create(request, organisation_id, count_id):
    ser = CountLineSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.add_count_line(request.user, organisation_id, count_id, ser.validated_data)
    )


@extend_schema(request=CountCompleteSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def count_complete(request, organisation_id, count_id):
    ser = CountCompleteSerializer(data=request.data or {})
    ser.is_valid(raise_exception=True)
    return Response(
        services.complete_count(request.user, organisation_id, count_id, ser.validated_data)
    )


@extend_schema(request=CountCancelSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def count_cancel(request, organisation_id, count_id):
    ser = CountCancelSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    return Response(
        services.cancel_count(request.user, organisation_id, count_id, ser.validated_data)
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def movement_list(request, organisation_id):
    return Response(
        services.list_movements(
            request.user,
            organisation_id,
            lot_id=request.query_params.get("lot_id") or None,
            location_id=request.query_params.get("location_id") or None,
            movement_type=request.query_params.get("movement_type") or None,
        )
    )
