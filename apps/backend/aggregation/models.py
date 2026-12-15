"""Aggregation batches and collection records (Phase 3).

Organisation-owned records covered by PostgreSQL RLS. Collection
quantities are operational records only; they do not create inventory
stock. Batch totals are computed from accepted collections.
"""

import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class BatchStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    OPEN = "open", "Open"
    CLOSED = "closed", "Closed"
    CANCELLED = "cancelled", "Cancelled"


class AggregationBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="aggregation_batches",
    )
    reference = models.CharField(max_length=40)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="aggregation_batches"
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit",
        on_delete=models.PROTECT,
        related_name="aggregation_batches",
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="aggregation_batches",
    )
    target_quantity = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    collection_location = models.CharField(max_length=200, blank=True)
    planned_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=BatchStatus.choices, default=BatchStatus.PLANNED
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
                fields=["organisation", "reference"], name="unique_batch_reference"
            ),
            models.CheckConstraint(
                condition=models.Q(target_quantity__isnull=True) | models.Q(target_quantity__gt=0),
                name="batch_target_quantity_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["organisation", "status"], name="batch_org_status_idx"),
            models.Index(fields=["organisation", "commodity"], name="batch_org_comm_idx"),
        ]

    def __str__(self):
        return f"{self.reference}: {self.title}"


class CollectionOutcome(models.TextChoices):
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"


class CollectionRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation",
        on_delete=models.CASCADE,
        related_name="collection_records",
    )
    batch = models.ForeignKey(
        AggregationBatch, on_delete=models.CASCADE, related_name="collections"
    )
    producer = models.ForeignKey(
        "suppliers.Producer", on_delete=models.PROTECT, related_name="collection_records"
    )
    production_location = models.ForeignKey(
        "suppliers.ProductionLocation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collection_records",
    )
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="collection_records"
    )
    quantity = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit",
        on_delete=models.PROTECT,
        related_name="collection_records",
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collection_records",
    )
    collection_date = models.DateField()
    outcome = models.CharField(
        max_length=20, choices=CollectionOutcome.choices, default=CollectionOutcome.ACCEPTED
    )
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collection_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-collection_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="collection_quantity_positive"
            )
        ]
        indexes = [
            models.Index(fields=["organisation", "batch"], name="collection_org_batch_idx"),
            models.Index(fields=["organisation", "producer"], name="collection_org_prod_idx"),
            models.Index(
                fields=["organisation", "collection_date"], name="collection_org_date_idx"
            ),
        ]
