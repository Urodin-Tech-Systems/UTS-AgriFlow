from rest_framework import serializers

from warehousing.models import AdjustmentDirection, AdjustmentReason


def _positive(value):
    if value <= 0:
        raise serializers.ValidationError("Quantity must be greater than zero.")
    return value


class WarehouseCreateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    name = serializers.CharField(max_length=200)
    address = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    capacity_quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, default=None, min_value=0
    )
    capacity_unit_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class WarehouseUpdateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40, required=False)
    name = serializers.CharField(max_length=200, required=False)
    address = serializers.CharField(max_length=300, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=["active", "archived"], required=False)
    capacity_quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, min_value=0
    )
    capacity_unit_id = serializers.UUIDField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class LocationCreateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    name = serializers.CharField(max_length=200)
    zone = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class LocationUpdateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40, required=False)
    name = serializers.CharField(max_length=200, required=False)
    zone = serializers.CharField(max_length=100, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=["active", "archived"], required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class ReceiptCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    source_collection_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    source_delivery_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    warehouse_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    location_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    receipt_date = serializers.DateField(required=False, allow_null=True, default=None)
    operation_date = serializers.DateField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    client_mutation_id = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )

    def validate_quantity(self, value):
        return _positive(value)

    def validate(self, attrs):
        if bool(attrs.get("source_collection_id")) == bool(attrs.get("source_delivery_id")):
            raise serializers.ValidationError(
                "Provide exactly one of source_collection_id or source_delivery_id."
            )
        if not attrs.get("receipt_date") and not attrs.get("operation_date"):
            raise serializers.ValidationError({"receipt_date": ["Receipt date is required."]})
        attrs["receipt_date"] = attrs.get("receipt_date") or attrs.get("operation_date")
        return attrs


class TransferCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    lot_id = serializers.UUIDField()
    from_location_id = serializers.UUIDField()
    to_location_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    operation_date = serializers.DateField(required=False, allow_null=True, default=None)
    date = serializers.DateField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    client_mutation_id = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )

    def validate_quantity(self, value):
        return _positive(value)

    def validate(self, attrs):
        attrs["operation_date"] = attrs.get("operation_date") or attrs.get("date")
        if not attrs["operation_date"]:
            raise serializers.ValidationError({"operation_date": ["Operation date is required."]})
        return attrs


class IssueCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    lot_id = serializers.UUIDField()
    location_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    operation_date = serializers.DateField(required=False, allow_null=True, default=None)
    date = serializers.DateField(required=False, allow_null=True, default=None)
    destination = serializers.CharField(
        max_length=300, required=False, allow_blank=True, default=""
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    client_mutation_id = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )

    def validate_quantity(self, value):
        return _positive(value)

    def validate(self, attrs):
        attrs["operation_date"] = attrs.get("operation_date") or attrs.get("date")
        if not attrs["operation_date"]:
            raise serializers.ValidationError({"operation_date": ["Operation date is required."]})
        return attrs


class AdjustmentCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    lot_id = serializers.UUIDField()
    location_id = serializers.UUIDField()
    quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, default=None, min_value=0
    )
    signed_quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, default=None
    )
    direction = serializers.ChoiceField(
        choices=AdjustmentDirection.choices, required=False, allow_null=True, default=None
    )
    reason_code = serializers.ChoiceField(choices=AdjustmentReason.choices)
    reason_text = serializers.CharField(required=False, allow_blank=True, default="")
    operation_date = serializers.DateField(required=False, allow_null=True, default=None)
    date = serializers.DateField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    client_mutation_id = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )

    def validate(self, attrs):
        attrs["operation_date"] = attrs.get("operation_date") or attrs.get("date")
        if not attrs["operation_date"]:
            raise serializers.ValidationError({"operation_date": ["Operation date is required."]})
        if attrs.get("signed_quantity") is None and attrs.get("quantity") is None:
            raise serializers.ValidationError({"quantity": ["Quantity is required."]})
        if attrs.get("signed_quantity") is not None and attrs["signed_quantity"] == 0:
            raise serializers.ValidationError(
                {"signed_quantity": ["Adjustment quantity must be non-zero."]}
            )
        if attrs.get("quantity") is not None and attrs["quantity"] <= 0:
            raise serializers.ValidationError({"quantity": ["Quantity must be greater than zero."]})
        if not attrs.get("direction") and attrs.get("signed_quantity") is None:
            raise serializers.ValidationError({"direction": ["Direction is required."]})
        return attrs


class ReversalSerializer(serializers.Serializer):
    reversal_reason = serializers.CharField(required=False, allow_blank=True, default="")
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    client_mutation_id = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )

    def validate(self, attrs):
        reason = (attrs.get("reversal_reason") or attrs.get("reason") or "").strip()
        if not reason:
            raise serializers.ValidationError(
                {"reversal_reason": ["A reversal reason is required."]}
            )
        attrs["reversal_reason"] = reason
        return attrs


class CountCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    location_id = serializers.UUIDField()
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class CountLineSerializer(serializers.Serializer):
    lot_id = serializers.UUIDField()
    counted_quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)


class CountCompleteSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class CountCancelSerializer(serializers.Serializer):
    cancellation_reason = serializers.CharField(required=False, allow_blank=True, default="")
    reason = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        reason = (attrs.get("cancellation_reason") or attrs.get("reason") or "").strip()
        if not reason:
            raise serializers.ValidationError(
                {"cancellation_reason": ["A cancellation reason is required."]}
            )
        attrs["cancellation_reason"] = reason
        return attrs
