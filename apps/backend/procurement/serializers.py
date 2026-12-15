from rest_framework import serializers

from procurement.models import DeliveryOutcome, SourcingStatus


class RequirementLineSerializer(serializers.Serializer):
    commodity_id = serializers.UUIDField()
    grade_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    quantity_required = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    unit_id = serializers.UUIDField()

    def validate_quantity_required(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity required must be greater than zero.")
        return value


class RequirementCreateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    required_by_date = serializers.DateField(required=False, allow_null=True, default=None)
    delivery_location = serializers.CharField(
        max_length=200, required=False, allow_blank=True, default=""
    )
    delivery_district = serializers.CharField(
        max_length=120, required=False, allow_blank=True, default=""
    )
    target_price_per_unit = serializers.DecimalField(
        max_digits=19,
        decimal_places=4,
        required=False,
        allow_null=True,
        default=None,
        min_value=0,
    )
    target_currency = serializers.CharField(
        max_length=3, required=False, allow_blank=True, default="MWK"
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    lines = RequirementLineSerializer(many=True)

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError("At least one requirement line is required.")
        return value


class RequirementUpdateSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40, required=False)
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    required_by_date = serializers.DateField(required=False, allow_null=True)
    delivery_location = serializers.CharField(max_length=200, required=False, allow_blank=True)
    delivery_district = serializers.CharField(max_length=120, required=False, allow_blank=True)
    target_price_per_unit = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, allow_null=True, min_value=0
    )
    target_currency = serializers.CharField(max_length=3, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class TransitionSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=25)


class SourcingCreateSerializer(serializers.Serializer):
    requirement_line_id = serializers.UUIDField()
    producer_id = serializers.UUIDField()
    production_location_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    unit_id = serializers.UUIDField()
    grade_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    sourced_date = serializers.DateField()
    status = serializers.ChoiceField(
        choices=SourcingStatus.choices, required=False, default=SourcingStatus.PLANNED
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value


class SourcingUpdateSerializer(serializers.Serializer):
    producer_id = serializers.UUIDField(required=False)
    production_location_id = serializers.UUIDField(required=False, allow_null=True)
    quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, min_value=0
    )
    unit_id = serializers.UUIDField(required=False)
    grade_id = serializers.UUIDField(required=False, allow_null=True)
    sourced_date = serializers.DateField(required=False)
    status = serializers.ChoiceField(choices=SourcingStatus.choices, required=False)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value


class DeliveryCreateSerializer(serializers.Serializer):
    requirement_line_id = serializers.UUIDField()
    aggregation_batch_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    unit_id = serializers.UUIDField()
    grade_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    delivery_date = serializers.DateField()
    delivery_location = serializers.CharField(
        max_length=200, required=False, allow_blank=True, default=""
    )
    outcome = serializers.ChoiceField(
        choices=DeliveryOutcome.choices, required=False, default=DeliveryOutcome.RECEIVED
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value


class DeliveryUpdateSerializer(serializers.Serializer):
    aggregation_batch_id = serializers.UUIDField(required=False, allow_null=True)
    quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, min_value=0
    )
    unit_id = serializers.UUIDField(required=False)
    grade_id = serializers.UUIDField(required=False, allow_null=True)
    delivery_date = serializers.DateField(required=False)
    delivery_location = serializers.CharField(max_length=200, required=False, allow_blank=True)
    outcome = serializers.ChoiceField(choices=DeliveryOutcome.choices, required=False)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value
