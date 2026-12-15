"""Organisation-owned producer/supplier profiles (Phase 2).

Every model carries ``organisation`` and is covered by PostgreSQL RLS
(tenant_isolation policy on organisation_id). Global catalogue records
(commodities, grades, units) are referenced, never duplicated.
"""

import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class ProducerKind(models.TextChoices):
    PRODUCER = "producer", "Producer"
    SUPPLIER = "supplier", "Supplier"
    BOTH = "both", "Producer and supplier"


class ProducerStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"
    SUSPENDED = "suspended", "Suspended"
    ARCHIVED = "archived", "Archived"


class Producer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation", on_delete=models.CASCADE, related_name="producers"
    )
    kind = models.CharField(
        max_length=20, choices=ProducerKind.choices, default=ProducerKind.PRODUCER
    )
    display_name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(max_length=254, blank=True)
    region = models.CharField(max_length=120, blank=True)
    district = models.CharField(max_length=120, blank=True)
    address_line = models.CharField(max_length=250, blank=True)
    status = models.CharField(
        max_length=20, choices=ProducerStatus.choices, default=ProducerStatus.ACTIVE
    )
    # Explicit publication only: never public unless an operator sets this.
    is_public_profile = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_name"]
        indexes = [
            models.Index(fields=["organisation", "status"], name="producer_org_status_idx"),
            models.Index(fields=["organisation", "kind"], name="producer_org_kind_idx"),
        ]

    def __str__(self):
        return self.display_name


class ProducerCommodity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation", on_delete=models.CASCADE, related_name="producer_commodities"
    )
    producer = models.ForeignKey(
        Producer, on_delete=models.CASCADE, related_name="commodities_supplied"
    )
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="producer_links"
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="producer_links",
    )
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["producer", "commodity"], name="unique_producer_commodity"
            )
        ]
        indexes = [models.Index(fields=["organisation", "commodity"], name="producer_comm_org_idx")]


class ProductionLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="production_locations",
    )
    producer = models.ForeignKey(
        Producer, on_delete=models.CASCADE, related_name="production_locations"
    )
    name = models.CharField(max_length=150)
    region = models.CharField(max_length=120, blank=True)
    district = models.CharField(max_length=120, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    size_hectares = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "producer", "name"], name="unique_producer_location_name"
            )
        ]


class ProductionRecordStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"


class ProductionRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="production_records",
    )
    producer = models.ForeignKey(
        Producer, on_delete=models.CASCADE, related_name="production_records"
    )
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="production_records"
    )
    location = models.ForeignKey(
        ProductionLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="production_records",
    )
    season = models.CharField(max_length=100)
    estimated_quantity = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit", on_delete=models.PROTECT, related_name="production_records"
    )
    planted_area_hectares = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    planting_date = models.DateField(null=True, blank=True)
    expected_harvest_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=ProductionRecordStatus.choices, default=ProductionRecordStatus.ACTIVE
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organisation", "producer"], name="production_org_producer_idx"),
            models.Index(fields=["organisation", "season"], name="production_org_season_idx"),
        ]
