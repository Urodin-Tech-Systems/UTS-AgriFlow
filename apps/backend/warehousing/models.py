"""Warehouses, stock lots and the immutable inventory ledger (Phase 4).

Balances are never stored: they are derived by summing signed
``InventoryMovement`` rows. Corrections are compensating ``reversal``
movements only; posted movements are never edited or deleted (the
runtime database role is additionally denied UPDATE/DELETE on the
movement table in the initial migration). A stock receipt creates
exactly one immutable ``StockLot``; model guards plus runtime grants
and an UPDATE/DELETE trigger protect the lot table.
"""

import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class RecordStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"


def _org(related):
    return models.ForeignKey(
        "organizations.Organisation", on_delete=models.CASCADE, related_name=related
    )


def _actor(related):
    return models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name=related,
    )


class Warehouse(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("warehouses")
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300, blank=True)
    # Capacity is recorded for operational reference only in v1; it is not
    # enforced against receipts (no unit mixing is attempted).
    capacity_quantity = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    capacity_unit = models.ForeignKey(
        "commodities.MeasurementUnit",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="warehouses_by_capacity",
    )
    status = models.CharField(
        max_length=20, choices=RecordStatus.choices, default=RecordStatus.ACTIVE
    )
    notes = models.TextField(blank=True)
    created_by = _actor("warehouses_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["organisation", "code"], name="unique_warehouse_code"),
        ]
        indexes = [models.Index(fields=["organisation", "status"], name="warehouse_org_status_idx")]


class StorageLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("storage_locations")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="locations")
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=200)
    zone = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20, choices=RecordStatus.choices, default=RecordStatus.ACTIVE
    )
    notes = models.TextField(blank=True)
    created_by = _actor("storage_locations_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "code"], name="unique_storage_location_code"
            ),
        ]
        indexes = [
            models.Index(fields=["organisation", "warehouse"], name="storloc_org_wh_idx"),
            models.Index(fields=["organisation", "status"], name="storloc_org_status_idx"),
        ]


class HeaderStatus(models.TextChoices):
    POSTED = "posted", "Posted"
    REVERSED = "reversed", "Reversed"


class StockReceipt(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("stock_receipts")
    reference = models.CharField(max_length=40)
    # Exactly one source (DB XOR check): an accepted aggregation
    # collection, or a received procurement delivery that is not linked
    # to an aggregation batch.
    source_collection = models.ForeignKey(
        "aggregation.CollectionRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_receipts",
    )
    source_delivery = models.ForeignKey(
        "procurement.DeliveryRecord",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_receipts",
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="stock_receipts"
    )
    location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="stock_receipts"
    )
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="stock_receipts"
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_receipts",
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit", on_delete=models.PROTECT, related_name="stock_receipts"
    )
    quantity = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    receipt_date = models.DateField()
    notes = models.TextField(blank=True)
    client_mutation_id = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=HeaderStatus.choices, default=HeaderStatus.POSTED
    )
    reversal_reason = models.TextField(blank=True)
    reversed_by = _actor("stock_receipts_reversed")
    reversed_at = models.DateTimeField(null=True, blank=True)
    reversal_client_mutation_id = models.CharField(max_length=100, null=True, blank=True)
    received_by = _actor("stock_receipts_received")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-receipt_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "reference"], name="unique_receipt_reference"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="receipt_quantity_positive"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(source_collection__isnull=False, source_delivery__isnull=True)
                    | models.Q(source_collection__isnull=True, source_delivery__isnull=False)
                ),
                name="receipt_exactly_one_source",
            ),
            models.UniqueConstraint(
                fields=["organisation", "client_mutation_id"],
                condition=models.Q(client_mutation_id__isnull=False),
                name="unique_receipt_client_mutation",
            ),
        ]
        indexes = [
            models.Index(fields=["organisation", "source_collection"], name="receipt_org_coll_idx"),
            models.Index(fields=["organisation", "source_delivery"], name="receipt_org_deliv_idx"),
            models.Index(fields=["organisation", "location"], name="receipt_org_loc_idx"),
            models.Index(fields=["organisation", "status"], name="receipt_org_status_idx"),
        ]


class StockLot(models.Model):
    """One traceable lot per receipt; commodity/grade/unit fixed at receipt."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("stock_lots")
    receipt = models.ForeignKey(StockReceipt, on_delete=models.PROTECT, related_name="lots")
    commodity = models.ForeignKey(
        "commodities.Commodity", on_delete=models.PROTECT, related_name="stock_lots"
    )
    grade = models.ForeignKey(
        "commodities.CommodityGrade",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_lots",
    )
    unit = models.ForeignKey(
        "commodities.MeasurementUnit", on_delete=models.PROTECT, related_name="stock_lots"
    )
    aggregation_batch = models.ForeignKey(
        "aggregation.AggregationBatch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_lots",
    )
    received_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-received_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["receipt"], name="unique_lot_per_receipt"),
        ]
        indexes = [
            models.Index(fields=["organisation", "commodity"], name="lot_org_comm_idx"),
            models.Index(fields=["organisation", "receipt"], name="lot_org_receipt_idx"),
            models.Index(fields=["organisation", "aggregation_batch"], name="lot_org_batch_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None and StockLot.objects.filter(pk=self.pk).exists():
            raise PermissionError("Stock lots are immutable after creation and cannot be updated.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError(
            "Stock lots cannot be deleted; correct stock with compensating movements."
        )


class MovementType(models.TextChoices):
    RECEIPT_IN = "receipt_in", "Receipt in"
    TRANSFER_IN = "transfer_in", "Transfer in"
    TRANSFER_OUT = "transfer_out", "Transfer out"
    ISSUE_OUT = "issue_out", "Issue out"
    ADJUSTMENT_IN = "adjustment_in", "Adjustment in"
    ADJUSTMENT_OUT = "adjustment_out", "Adjustment out"
    COUNT_IN = "count_in", "Count correction in"
    COUNT_OUT = "count_out", "Count correction out"
    REVERSAL = "reversal", "Reversal"


POSITIVE_TYPES = (
    MovementType.RECEIPT_IN,
    MovementType.TRANSFER_IN,
    MovementType.ADJUSTMENT_IN,
    MovementType.COUNT_IN,
)
NEGATIVE_TYPES = (
    MovementType.TRANSFER_OUT,
    MovementType.ISSUE_OUT,
    MovementType.ADJUSTMENT_OUT,
    MovementType.COUNT_OUT,
)


class InventoryMovement(models.Model):
    """Append-only signed ledger row. Balances are SUM(quantity)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("inventory_movements")
    lot = models.ForeignKey(StockLot, on_delete=models.PROTECT, related_name="movements")
    location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="inventory_movements"
    )
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = models.DecimalField(max_digits=19, decimal_places=4)
    receipt = models.ForeignKey(
        StockReceipt, on_delete=models.PROTECT, null=True, blank=True, related_name="movements"
    )
    transfer = models.ForeignKey(
        "StockTransfer", on_delete=models.PROTECT, null=True, blank=True, related_name="movements"
    )
    issue = models.ForeignKey(
        "StockIssue", on_delete=models.PROTECT, null=True, blank=True, related_name="movements"
    )
    adjustment = models.ForeignKey(
        "StockAdjustment", on_delete=models.PROTECT, null=True, blank=True, related_name="movements"
    )
    count_line = models.ForeignKey(
        "StockCountLine", on_delete=models.PROTECT, null=True, blank=True, related_name="movements"
    )
    # Intentionally not a database FK (db_constraint=False): PostgreSQL's
    # referential-integrity check for an inserted reversal row acquires a
    # FOR KEY SHARE lock on the referenced movement, which requires UPDATE
    # privilege on this table. The runtime role (agriflow_app) must not hold
    # UPDATE/DELETE on the ledger, so a self-FK would make every reversal
    # insert fail on PostgreSQL. Integrity is enforced by the reversal
    # services, which only set this from a movement fetched under lock in
    # the same transaction; referenced movements are immutable and cannot
    # be deleted by the runtime role, so the link cannot dangle.
    reversal_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
        db_constraint=False,
    )
    reason = models.TextField(blank=True)
    actor = _actor("inventory_movements_actor")
    client_mutation_id = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0) | models.Q(quantity__lt=0),
                name="movement_quantity_nonzero",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(movement_type__in=list(POSITIVE_TYPES), quantity__gt=0)
                    | models.Q(movement_type__in=list(NEGATIVE_TYPES), quantity__lt=0)
                    | models.Q(movement_type=MovementType.REVERSAL, quantity__gt=0)
                    | models.Q(movement_type=MovementType.REVERSAL, quantity__lt=0)
                ),
                name="movement_sign_matches_type",
            ),
        ]
        indexes = [
            models.Index(fields=["organisation", "lot", "location"], name="mov_org_lot_loc_idx"),
            models.Index(fields=["organisation", "location", "lot"], name="mov_org_loc_lot_idx"),
            models.Index(fields=["organisation", "created_at"], name="mov_org_created_idx"),
            models.Index(fields=["organisation", "movement_type"], name="mov_org_type_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None and InventoryMovement.objects.filter(pk=self.pk).exists():
            raise PermissionError("Inventory movements are append-only and cannot be modified.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Inventory movements are append-only and cannot be deleted.")


class _Header(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = models.ForeignKey(
        "organizations.Organisation", on_delete=models.CASCADE, related_name="%(class)s_org_headers"
    )
    reference = models.CharField(max_length=40)
    lot = models.ForeignKey(StockLot, on_delete=models.PROTECT, related_name="%(class)ss")
    quantity = models.DecimalField(
        max_digits=19, decimal_places=4, validators=[MinValueValidator(0)]
    )
    operation_date = models.DateField()
    notes = models.TextField(blank=True)
    client_mutation_id = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=HeaderStatus.choices, default=HeaderStatus.POSTED
    )
    reversal_reason = models.TextField(blank=True)
    reversed_by = _actor("%(class)ss_reversed")
    reversed_at = models.DateTimeField(null=True, blank=True)
    reversal_client_mutation_id = models.CharField(max_length=100, null=True, blank=True)
    created_by = _actor("%(class)ss_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class StockTransfer(_Header):
    from_location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="transfers_out"
    )
    to_location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="transfers_in"
    )

    class Meta:
        ordering = ["-operation_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "reference"], name="unique_transfer_reference"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="transfer_quantity_positive"
            ),
            models.CheckConstraint(
                condition=~models.Q(from_location=models.F("to_location")),
                name="transfer_locations_differ",
            ),
            models.UniqueConstraint(
                fields=["organisation", "client_mutation_id"],
                condition=models.Q(client_mutation_id__isnull=False),
                name="unique_transfer_client_mutation",
            ),
        ]
        indexes = [models.Index(fields=["organisation", "lot"], name="transfer_org_lot_idx")]


class StockIssue(_Header):
    location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="stock_issues"
    )
    destination = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-operation_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "reference"], name="unique_issue_reference"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="issue_quantity_positive"
            ),
            models.UniqueConstraint(
                fields=["organisation", "client_mutation_id"],
                condition=models.Q(client_mutation_id__isnull=False),
                name="unique_issue_client_mutation",
            ),
        ]
        indexes = [models.Index(fields=["organisation", "lot"], name="issue_org_lot_idx")]


class AdjustmentDirection(models.TextChoices):
    IN = "in", "In"
    OUT = "out", "Out"


class AdjustmentReason(models.TextChoices):
    DAMAGE = "damage", "Damage"
    SPOILAGE = "spoilage", "Spoilage / moisture"
    THEFT_SHORTAGE = "theft_shortage", "Theft / shortage"
    DOWNGRADE = "downgrade", "Downgrade"
    COUNT_CORRECTION = "count_correction", "Count correction"
    OTHER = "other", "Other"


class StockAdjustment(_Header):
    location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="stock_adjustments"
    )
    direction = models.CharField(max_length=10, choices=AdjustmentDirection.choices)
    reason_code = models.CharField(max_length=30, choices=AdjustmentReason.choices)
    reason_text = models.TextField(blank=True)

    class Meta:
        ordering = ["-operation_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "reference"], name="unique_adjustment_reference"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="adjustment_quantity_positive"
            ),
            models.UniqueConstraint(
                fields=["organisation", "client_mutation_id"],
                condition=models.Q(client_mutation_id__isnull=False),
                name="unique_adjustment_client_mutation",
            ),
        ]
        indexes = [models.Index(fields=["organisation", "lot"], name="adjustment_org_lot_idx")]

    @property
    def signed_quantity(self):
        return self.quantity if self.direction == AdjustmentDirection.IN else -self.quantity


class CountStatus(models.TextChoices):
    OPEN = "open", "Open"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class StockCount(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("stock_counts")
    reference = models.CharField(max_length=40)
    location = models.ForeignKey(
        StorageLocation, on_delete=models.PROTECT, related_name="stock_counts"
    )
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="stock_counts")
    status = models.CharField(max_length=20, choices=CountStatus.choices, default=CountStatus.OPEN)
    notes = models.TextField(blank=True)
    opened_by = _actor("stock_counts_opened")
    opened_at = models.DateTimeField(auto_now_add=True)
    completed_by = _actor("stock_counts_completed")
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = _actor("stock_counts_cancelled")
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "reference"], name="unique_count_reference"
            ),
            models.UniqueConstraint(
                fields=["organisation", "location"],
                condition=models.Q(status=CountStatus.OPEN),
                name="unique_open_count_per_location",
            ),
        ]
        indexes = [
            models.Index(
                fields=["organisation", "location", "status"], name="count_org_loc_status_idx"
            ),
        ]


class StockCountLine(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organisation = _org("stock_count_lines")
    count = models.ForeignKey(StockCount, on_delete=models.PROTECT, related_name="lines")
    lot = models.ForeignKey(StockLot, on_delete=models.PROTECT, related_name="count_lines")
    system_quantity = models.DecimalField(max_digits=19, decimal_places=4)
    counted_quantity = models.DecimalField(max_digits=19, decimal_places=4, null=True, blank=True)
    variance_quantity = models.DecimalField(max_digits=19, decimal_places=4, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "count", "lot"], name="unique_count_line_lot"
            ),
            models.CheckConstraint(
                condition=models.Q(counted_quantity__isnull=True)
                | models.Q(counted_quantity__gte=0),
                name="count_line_counted_nonnegative",
            ),
        ]
        indexes = [models.Index(fields=["organisation", "count"], name="countline_org_count_idx")]
