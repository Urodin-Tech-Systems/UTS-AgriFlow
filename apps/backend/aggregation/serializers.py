from rest_framework import serializers

from aggregation.models import CollectionOutcome


def _positive_quantity(value):
    if value <= 0:
        raise serializers.ValidationError("Quantity must be greater than zero.")
    return value


class BatchCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    commodity_id = serializers.UUIDField()
    unit_id = serializers.UUIDField()
    grade_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    target_quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, default=None, min_value=0
    )
    collection_location = serializers.CharField(
        max_length=200, required=False, allow_blank=True, default=""
    )
    planned_date = serializers.DateField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_target_quantity(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Target quantity must be greater than zero.")
        return value


class BatchUpdateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False)
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    commodity_id = serializers.UUIDField(required=False)
    unit_id = serializers.UUIDField(required=False)
    grade_id = serializers.UUIDField(required=False, allow_null=True)
    target_quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, min_value=0
    )
    collection_location = serializers.CharField(max_length=200, required=False, allow_blank=True)
    planned_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_target_quantity(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Target quantity must be greater than zero.")
        return value


class BatchTransitionSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=20)


class CollectionCreateSerializer(serializers.Serializer):
    producer_id = serializers.UUIDField()
    production_location_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    commodity_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    unit_id = serializers.UUIDField()
    grade_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    collection_date = serializers.DateField()
    outcome = serializers.ChoiceField(
        choices=CollectionOutcome.choices, required=False, default=CollectionOutcome.ACCEPTED
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_quantity(self, value):
        return _positive_quantity(value)
