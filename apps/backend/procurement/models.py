"""Procurement requirements, sourcing progress and deliveries (Phase 3).

Organisation-owned records covered by PostgreSQL RLS. Quantities are
Decimal and each requirement line fixes one unit; sourcing and delivery
quantities must use that exact unit. Fulfilment is derived from received
deliveries only -- no inventory or financial records are created here.
"""

import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class RequirementStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    OPEN = "open", "Open"
    PARTIALLY_FULFILLED = "partially_fulfilled", "Partially fulfilled"
    FULFILLED = "fulfilled", "Fulfilled"
    CANCELLED = "cancelled", "Cancelled"
    EXPIRED = "expired", "Expired"


class ProcurementRequirement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="procurement_requirements",
    )
    reference = models.CharField(max_length=40)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    required_by_date = models.DateField(null=True, blank=True)
    delivery_location = models.CharField(max_length=200, blank=True)
    delivery_district = models.CharField(max_length=120, blank=True)
    target_price_per_unit = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    target_currency = models.CharField(max_length=3, default="MWK")
    status = models.CharField(
        max_length=25, choices=RequirementStatus.choices, default=RequirementStatus.DRAFT
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "reference"], name="unique_requirement_reference"
            ),
            models.CheckConstraint(
                condition=models.Q(target_price_per_unit__isnull=True)
                | models.Q(target_price_per_unit__gte=0),
                name="requirement_target_price_non_negative",
            ),
        ]
        indexes = [
            models.Index(fields=["organisation", "status"], name="req_org_status_idx"),
            models.Index(fields=["organisation", "required_by_date"], name="req_org_date_idx"),
        ]

    def __str__(self):
        return f"{self.reference}: {self.title}"


class RequirementLine(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="procurement_lines",
    )
    requirement = models.ForeignKey(
        ProcurementRequirement, on_delete=models.CASCADE, related_name="lines"
    )
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="requirement_lines"
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requirement_lines",
    )
    quantity_required = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit",
        on_delete=models.PROTECT,
        related_name="requirement_lines",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity_required__gt=0),
                name="requirement_line_quantity_positive",
            )
        ]
        indexes = [
            models.Index(fields=["organisation", "commodity"], name="reqline_org_comm_idx"),
            models.Index(fields=["requirement"], name="reqline_requirement_idx"),
        ]


class SourcingStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    COMMITTED = "committed", "Committed"
    RECEIVED = "received", "Received"
    CANCELLED = "cancelled", "Cancelled"


class SourcingRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="sourcing_records",
    )
    requirement_line = models.ForeignKey(
        RequirementLine, on_delete=models.CASCADE, related_name="sourcing_records"
    )
    producer = models.ForeignKey(
        "suppliers.Producer", on_delete=models.PROTECT, related_name="sourcing_records"
    )
    production_location = models.ForeignKey(
        "suppliers.ProductionLocation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sourcing_records",
    )
    quantity = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit",
        on_delete=models.PROTECT,
        related_name="sourcing_records",
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sourcing_records",
    )
    sourced_date = models.DateField()
    status = models.CharField(
        max_length=20, choices=SourcingStatus.choices, default=SourcingStatus.PLANNED
    )
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sourcing_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-sourced_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="sourcing_quantity_positive"
            )
        ]
        indexes = [
            models.Index(fields=["organisation", "requirement_line"], name="sourcing_org_line_idx"),
            models.Index(fields=["organisation", "producer"], name="sourcing_org_prod_idx"),
            models.Index(fields=["organisation", "status"], name="sourcing_org_status_idx"),
        ]


class DeliveryOutcome(models.TextChoices):
    RECEIVED = "received", "Received"
    REJECTED = "rejected", "Rejected"


class DeliveryRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="delivery_records",
    )
    requirement_line = models.ForeignKey(
        RequirementLine, on_delete=models.PROTECT, related_name="deliveries"
    )
    aggregation_batch = models.ForeignKey(
        "aggregation.AggregationBatch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deliveries",
    )
    quantity = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit",
        on_delete=models.PROTECT,
        related_name="delivery_records",
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delivery_records",
    )
    delivery_date = models.DateField()
    delivery_location = models.CharField(max_length=200, blank=True)
    outcome = models.CharField(
        max_length=20, choices=DeliveryOutcome.choices, default=DeliveryOutcome.RECEIVED
    )
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delivery_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-delivery_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="delivery_quantity_positive"
            )
        ]
        indexes = [
            models.Index(fields=["organisation", "requirement_line"], name="delivery_org_line_idx"),
            models.Index(fields=["organisation", "delivery_date"], name="delivery_org_date_idx"),
            models.Index(fields=["organisation", "outcome"], name="delivery_org_outcome_idx"),
        ]
