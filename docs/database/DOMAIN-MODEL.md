# AgriFlow initial domain model (Workstream C — design for review, not yet implemented)

Status: **Proposed for Phase 1+ implementation.** Only the Phase 0 skeleton (`core` health) exists in code. Every tenant-owned entity below carries `organisation_id` (UUID, FK), `created_at/updated_at`, and is covered by PostgreSQL RLS (ADR-0004) plus application authorization. Global entities (User identities, Commodity catalogue reference data, SubscriptionPlan catalogue, Module catalogue) are platform-owned, not tenant-owned.

Conventions: UUID PKs; money `NUMERIC(19,4)` + `currency CHAR(3)`; quantities `NUMERIC` with preserved original unit/qty + canonical kg/litre where a conversion rule exists; lifecycle `status` enums per entity; soft-state via status, never silent deletes for posted commercial/financial/stock history; idempotency key unique per (organisation, client_mutation_id) for offline submissions.

## Identity & organisation (Phase 1)
- `User` (global): email/phone, password hash, MFA flag, verification level, status.
- `UserProfile`, `UserContact`, `UserVerification`, `UserSession` (revocable).
- `Organisation` (tenant root): legal/trading name, type, verification status, status (active/suspended/closed).
- `OrganisationMembership`: (user, organisation) unique; status invited/active/suspended/left.
- `Role` (org-scoped or predefined template), `Permission` (catalogue: `module.resource.action`), `RolePermission`, `MembershipRole`.
- `OrganisationInvitation`.
Cardinality: User 1—N Memberships; Organisation 1—N Memberships/Roles; Role N—M Permission via RolePermission.

## Subscriptions & modules (Phase 2)
- `SubscriptionPlan` (platform catalogue), `Module` (catalogue), `ModuleDependency` (module → required module).
- `Subscription` (organisation, plan, billing period, status incl. grace/suspended), `ModuleEntitlement` (subscription+module), `OrganisationModule` (activation state/config JSON only for genuine config), `UsageRecord`, `SubscriptionInvoice`, `SubscriptionPayment` (record-only, provider-confirmed flag), `BillingEvent` (audit-grade).
Rule: backend entitlement check on every module API; deactivation sets state, retains data.

## Agricultural foundation (Phase 3)
- `CommodityCategory`, `Commodity`, `CommodityVariety`, `CommodityGrade`, `QualityAttribute` (+ per-commodity allowed attributes), `MeasurementUnit`, `UnitConversion` (explicit, scoped by commodity/agreement), `AgriculturalLocation`.
- `SupplierProfile`/`FarmerProfile`: link a global `User` (single identity) to tenant-scoped supplier relationships; `FarmerGroup`, `FarmerGroupMembership`. Private by default; marketplace publication is a separate explicit flag/record.

## Marketplace (Phase 4)
- `ProduceListing` (owner user/org, commodity, qty+unit, location, price basis, quality, status Draft→Published→Reserved→Completed/Closed/Expired/Suspended, visibility), `BuyerRequirement`, `Offer`, `CounterOffer`, `MarketplaceConversation`, `TransactionAgreement`, `MarketplaceTransaction` → may spawn procurement/finance records. Distinguish enquiry/offer/agreement/PO/delivery/settlement (§5.4).

## Procurement & aggregation (Phase 5)
- `ProcurementCampaign` (target qty, period, price rules, budget, eligibility), `ProcurementRequirement`, `PurchaseRequest`, `PurchaseOrder`+`PurchaseOrderItem`, `ProcurementAssignment` (agent×campaign×centre), `ProcurementApproval` (configurable thresholds), `ProcurementReceipt`.
- `CollectionCentre`, `CollectionAssignment`, `DeliveryRecord` (supplier, campaign, gross/tare/net, deductions, accepted/rejected — corrections as new records/reversals), `WeighingRecord`, `QualityInspection` (attribute values JSON per configured attribute + grade FK), `AggregationLot`, `LotContribution` (lot → delivery quantities; preserves provenance), `RejectionRecord`.

## Warehousing (Phase 6)
- `Warehouse`, `WarehouseZone`, `GoodsReceivedNote`, `WarehouseBatch` (from lot/GRN), `InventoryItem` (batch balance derived), `InventoryMovement` (immutable movement ledger: receipt/reserve/transfer/dispatch/adjust/loss — balances never edited directly), `StockReservation`, `StockTransfer` (origin+destination), `StockAdjustment` (authorised, reason), `StockLoss`. Valuation policy configurable (weighted-average candidate, Q12).

## Logistics (Phase 7)
- `Transporter`, `Vehicle`, `Driver`, `TransportRequest`, `TransportQuotation`, `TransportAssignment`, `Consignment`, `DispatchRecord`, `DeliveryConfirmation`, `ProofOfDelivery` (qty accepted/rejected, timestamp, docs).

## Finance (Phase 8)
- `FinancialAccount`, `SupplierPayable` (from accepted deliveries: gross−deductions±adjustments=net payable), `CustomerReceivable`, `Invoice`+`InvoiceItem`, `Payment` (channel, reference unique-guarded, recorded-vs-provider-confirmed), `PaymentAllocation`, `Expense`, `TransactionCost`, `FinancialAdjustment` (auditable corrections only), `ReconciliationRecord`.

## Cross-cutting
- `AuditEvent` (actor, org context, action, target, before/after, reason, correlation id) — append-only.
- `FileObject` (S3 key, owner org/user, content type, visibility) — access via authorised signed URLs only.
- `SyncMutation` (offline idempotency: org, client id, payload hash, server result, conflict state).
- `Notification` + preferences. Intelligence reads via authorised reporting services/views (§18.10); no duplicate analytical DB initially.

## Traceability invariants to enforce in services+tests
1. LotContribution quantities sum ≤ accepted DeliveryRecord quantity; WarehouseBatch provenance traces to lots → deliveries → supplier relationships.
2. Inventory balances = replay of InventoryMovement; no negative stock where prohibited; duplicate movements rejected via idempotency/unique refs.
3. Payables derive from accepted quantities × agreed price − approved deductions; payments allocate explicitly; corrections are adjustments.
4. Every tenant query passes membership + entitlement + RLS checks; public marketplace reads only Published, visibility-permitted records and synthetic-safe fields.

See `ERD.md` for the Mermaid diagram.

## Procurement & aggregation — implemented foundation (Phase 3, ADR-0013)

Implemented entities (all organisation-owned, tenant-scoped, FORCE RLS):

- `ProcurementRequirement` (`REQ-####` per-organisation reference, title, required-by date, delivery location/district, optional target price+currency, notes, status draft/open/partially_fulfilled/fulfilled/cancelled/expired). Partially/fulfilled are derived from received deliveries.
- `RequirementLine` (requirement, global commodity, optional grade, quantity_required Decimal, unit). Line unit is fixed for all dependent records.
- `SourcingRecord` (line, producer, optional production location, quantity/unit/grade, sourced date, status planned/committed/received/cancelled, recorded-by). Progress traceability only — not a purchase.
- `DeliveryRecord` (line, optional aggregation batch, quantity/unit/grade, delivery date/location, outcome received/rejected, recorded-by). Accepted deliveries cannot over-fulfil a line; no inventory/financial records are created.
- `AggregationBatch` (`AGG-####`, title, commodity, unit, optional grade, optional target quantity, collection location, planned date, status planned/open/closed/cancelled).
- `CollectionRecord` (batch, producer, optional location, commodity, quantity/unit/grade, collection date, outcome accepted/rejected, recorded-by). `quantity_collected` counts accepted outcomes only.

Validation invariants: producer must be linked to the commodity (`ProducerCommodity`); location must belong to the producer; delivery↔batch commodity must match the line commodity; quantities positive Decimals via serializer, service and DB check constraints. The broader `ProcurementCampaign`/`PurchaseOrder`/`AggregationLot` concepts above remain later-phase design. See `docs/development/PHASE3-IMPLEMENTATION-REPORT.md`.
