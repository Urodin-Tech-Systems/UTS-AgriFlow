from django.urls import path

from warehousing import views

P = "organisations/<uuid:organisation_id>"

urlpatterns = [
    path(f"{P}/warehouses", views.warehouse_list_create, name="warehouse-list-create"),
    path(f"{P}/warehouses/<uuid:warehouse_id>", views.warehouse_detail, name="warehouse-detail"),
    path(
        f"{P}/warehouses/<uuid:warehouse_id>/locations",
        views.location_list_create,
        name="location-list-create",
    ),
    path(
        f"{P}/storage-locations/<uuid:location_id>", views.location_update, name="location-update"
    ),
    path(
        f"{P}/inventory/eligible-sources", views.eligible_sources, name="inventory-eligible-sources"
    ),
    path(f"{P}/stock-receipts", views.receipt_list_create, name="stock-receipt-list-create"),
    path(
        f"{P}/stock-receipts/<uuid:receipt_id>", views.receipt_detail, name="stock-receipt-detail"
    ),
    path(
        f"{P}/stock-receipts/<uuid:receipt_id>/reversals",
        views.receipt_reversal,
        name="stock-receipt-reversal",
    ),
    path(f"{P}/stock-balances", views.balance_list, name="stock-balance-list"),
    path(f"{P}/stock-lots", views.lot_list, name="stock-lot-list"),
    path(f"{P}/stock-lots/<uuid:lot_id>", views.lot_detail, name="stock-lot-detail"),
    path(f"{P}/stock-transfers", views.transfer_list_create, name="stock-transfer-list-create"),
    path(
        f"{P}/stock-transfers/<uuid:transfer_id>/reversals",
        views.transfer_reversal,
        name="stock-transfer-reversal",
    ),
    path(f"{P}/stock-issues", views.issue_list_create, name="stock-issue-list-create"),
    path(
        f"{P}/stock-issues/<uuid:issue_id>/reversals",
        views.issue_reversal,
        name="stock-issue-reversal",
    ),
    path(
        f"{P}/stock-adjustments", views.adjustment_list_create, name="stock-adjustment-list-create"
    ),
    path(
        f"{P}/stock-adjustments/<uuid:adjustment_id>/reversals",
        views.adjustment_reversal,
        name="stock-adjustment-reversal",
    ),
    path(f"{P}/stock-counts", views.count_list_create, name="stock-count-list-create"),
    path(f"{P}/stock-counts/<uuid:count_id>", views.count_detail, name="stock-count-detail"),
    path(
        f"{P}/stock-counts/<uuid:count_id>/lines",
        views.count_line_create,
        name="stock-count-line-create",
    ),
    path(
        f"{P}/stock-counts/<uuid:count_id>/complete",
        views.count_complete,
        name="stock-count-complete",
    ),
    path(f"{P}/stock-counts/<uuid:count_id>/cancel", views.count_cancel, name="stock-count-cancel"),
    path(f"{P}/inventory-movements", views.movement_list, name="inventory-movement-list"),
]
