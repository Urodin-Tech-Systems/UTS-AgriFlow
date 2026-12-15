# ADR-0013: Procurement and Aggregation Domain Foundation

- Status: Accepted (Phase 3 implementation)
- Date: 2026-12-15

## Context

Phase 2 delivered the global commodity catalogue and organisation-owned
producer, production-location and production-record domains. Phase 3
connects recorded demand to organised sourcing and produce collection for
the commodity trader/aggregator pilot, without introducing marketplace,
financial, inventory or logistics functionality.

## Decision

Two new Django apps inside the modular monolith:

- `procurement` -- `ProcurementRequirement` (organisation-owned header with
  human-readable per-organisation reference, lifecycle status, optional
  target price with currency, delivery intent, dates, notes),
  `RequirementLine` (one commodity/grade/unit/quantity per line, so a
  requirement may span multiple commodities without duplicating headers),
  `SourcingRecord` (progress against a line: producer, optional production
  location, quantity, unit/grade, date, lifecycle), and `DeliveryRecord`
  (quantity delivered against a line, optional aggregation batch link,
  outcome, date, location, recorded-by).
- `aggregation` -- `AggregationBatch` (reference, commodity, unit, optional
  grade and target quantity, collection location/date, lifecycle) and
  `CollectionRecord` (producer, optional production location, quantity,
  unit, grade, date, outcome, recorded-by).

Key rules:

- All records are organisation-owned and covered by PostgreSQL RLS with the
  existing transaction-local tenant context; global catalogue rows are
  referenced, never copied.
- Quantities are `Decimal`; a line's unit is fixed, and sourcing, collection
  and delivery quantities must use that exact unit (no implicit conversion).
- Fulfilment is derived only from *received* deliveries: a requirement is
  `partially_fulfilled` when any line has received quantity and
  `fulfilled` when every line is fully received. Accepted deliveries may
  never over-fulfil a line. Manual transitions cannot set the derived
  states.
- Sourcing and collection records are operational progress records, not
  purchases, stock or payments. No inventory ledger, ledger entry or
  financial transaction is created by any Phase 3 workflow; collected,
  aggregated and delivered quantities are reported as computed sums of the
  underlying records.
- Producers must actually supply the relevant commodity (Phase 2
  `ProducerCommodity` link) and locations must belong to the producer.
- Permissions: `procurement.view/manage`, `aggregation.view/manage`,
  assigned to existing system roles conservatively (see
  `organizations/permissions.py`); deny-by-default.

## Consequences

Later phases (warehousing/inventory, payments/settlement, logistics,
marketplace publication) can attach to these references. The domain
model keeps traceability requirement -> sourcing -> producer/location and
batch -> collection -> producer/location, and delivery -> line (+ batch).
