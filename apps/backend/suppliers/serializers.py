from rest_framework import serializers

from suppliers.models import ProducerKind, ProducerStatus


class ProducerCreateSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(
        choices=ProducerKind.choices, required=False, default=ProducerKind.PRODUCER
    )
    display_name = serializers.CharField(max_length=200)
    contact_person = serializers.CharField(
        max_length=150, required=False, allow_blank=True, default=""
    )
    phone = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    region = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    district = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    address_line = serializers.CharField(
        max_length=250, required=False, allow_blank=True, default=""
    )
    is_public_profile = serializers.BooleanField(required=False, default=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ProducerUpdateSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=ProducerKind.choices, required=False)
    display_name = serializers.CharField(max_length=200, required=False)
    contact_person = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=50, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    region = serializers.CharField(max_length=120, required=False, allow_blank=True)
    district = serializers.CharField(max_length=120, required=False, allow_blank=True)
    address_line = serializers.CharField(max_length=250, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=ProducerStatus.choices, required=False)
    is_public_profile = serializers.BooleanField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class ProducerCommoditySerializer(serializers.Serializer):
    commodity_id = serializers.UUIDField()
    grade_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    is_primary = serializers.BooleanField(required=False, default=False)


class ProductionLocationSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    region = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    district = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True, default=None
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True, default=None
    )
    size_hectares = serializers.DecimalField(
        max_digits=12, decimal_places=4, required=False, allow_null=True, default=None
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ProductionLocationUpdateSerializer(ProductionLocationSerializer):
    name = serializers.CharField(max_length=150, required=False)


class ProductionRecordSerializer(serializers.Serializer):
    producer_id = serializers.UUIDField()
    commodity_id = serializers.UUIDField()
    location_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    season = serializers.CharField(max_length=100)
    estimated_quantity = serializers.DecimalField(max_digits=19, decimal_places=4, min_value=0)
    unit_id = serializers.UUIDField()
    planted_area_hectares = serializers.DecimalField(
        max_digits=12, decimal_places=4, required=False, allow_null=True, default=None, min_value=0
    )
    planting_date = serializers.DateField(required=False, allow_null=True, default=None)
    expected_harvest_date = serializers.DateField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ProductionRecordUpdateSerializer(serializers.Serializer):
    producer_id = serializers.UUIDField(required=False)
    commodity_id = serializers.UUIDField(required=False)
    location_id = serializers.UUIDField(required=False, allow_null=True)
    season = serializers.CharField(max_length=100, required=False)
    estimated_quantity = serializers.DecimalField(
        max_digits=19, decimal_places=4, required=False, min_value=0
    )
    unit_id = serializers.UUIDField(required=False)
    planted_area_hectares = serializers.DecimalField(
        max_digits=12, decimal_places=4, required=False, allow_null=True, min_value=0
    )
    planting_date = serializers.DateField(required=False, allow_null=True)
    expected_harvest_date = serializers.DateField(required=False, allow_null=True)
    status = serializers.ChoiceField(choices=["active", "archived"], required=False)
    notes = serializers.CharField(required=False, allow_blank=True)
