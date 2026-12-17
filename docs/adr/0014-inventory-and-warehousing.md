# ADR-0014: Inventory and Warehousing Foundation

- Status: Accepted (Phase 4 implementation)
- Date: 2026-12-16

## Context

Phases 2–3 record what producers supply and what the organisation
procures and aggregates. Phase 4 must account for produce once it is
physically received: where it is stored, in what quantity, and how it
moves, is issued, adjusted and counted — without introducing finance,
logistics or marketplace transactions.

## Decision

One new Django app, `warehousing`, inside the modular monolith:

- `Warehouse` and `StorageLocation` are organisation-owned; codes are
  unique per organisation; records are archived (`status`), never
  deleted. Archiving a location requires zero derived stock and no open
  stock count; archiving a warehouse requires every child location to
  be archived and zero stock in every location (no auto-archiving or
  stock movement). Archived warehouses reject new locations and
  location reactivation; reactivating a warehouse does not
  auto-reactivate its locations. Capacity is recorded for information
  and is not enforced in v1.
- `StockReceipt` references **exactly one** source (database XOR check):
  an accepted `CollectionRecord` or a received `DeliveryRecord`. A
  delivery linked to an aggregation batch is **not** directly
  receivable; its produce is received through accepted collections
  (approved decision D1). Partial receipts are allowed; cumulative net
  posted receipts per source may never exceed the source quantity, and
  remaining eligible quantity is derived from the source quantity minus
  net posted receipts (reversals restore eligibility). Receipt identity
  is fixed by the source record's commodity, grade and unit — exact
  unit only, no conversion in v1.
- Each receipt creates **exactly one** `StockLot` (approved decision
  D3), enforced by a database uniqueness constraint. Lot
  commodity/grade/unit are fixed at receipt; collection receipts also
  link the aggregation batch (`batch` FK, PROTECT) for provenance.
  Lots are immutable: model guards and a PostgreSQL trigger reject
  updates/deletes, and runtime UPDATE/DELETE are revoked. The runtime
  role retains column-level UPDATE on the non-business `updated_at`
  column only because PostgreSQL's FK `FOR KEY SHARE` check on
  referencing inserts requires UPDATE privilege on at least one column;
  the trigger still rejects every row update.
- `InventoryMovement` is the immutable signed ledger. Balances are
  **derived** (`SUM(quantity)` per lot/location); no authoritative
  balance column is stored or edited. Movement sign must match type
  (database checks): `receipt_in`, `transfer_in`, `adjustment_in`,
  `count_in` are positive; `transfer_out`, `issue_out`,
  `adjustment_out`, `count_out` are negative; `reversal` carries either
  sign. `StockTransfer` (paired ± movements), `StockIssue` and
  `StockAdjustment` are headers over ledger movements. Physical on-hand
  only: available equals on-hand in v1; no reservations, valuation,
  COGS or payments.
- Adjustments require a reason code (`damage`, `spoilage`,
  `theft_shortage`, `downgrade`, `count_correction`, `other` — `other`
  requires free text) and the separate `inventory.adjust` permission
  (approved decision D2).
- **Reversals** post compensating movements only; originals are never
  edited or deleted (model guards plus revoked runtime UPDATE/DELETE).
  Reversal is full-only, atomic with the header status flip and audit
  event, requires a reason, is idempotent via `client_mutation_id`,
  and uses the original operation's permission. Eligibility is
  ledger-history based, never a current-balance check alone:
  receipt reversal requires the lot to contain only the receipt
  movement; transfer reversal requires no later movements on the lot;
  adjustment-in reversal requires no later movements and sufficient
  balance; issue and adjustment-out reversals restore stock and are
  allowed when the location is not frozen. Unsafe reversals are
  rejected; the corrective workflow is a new adjustment. No cascading
  reversals. One deliberate exception: `reversal_of` is a
  `ForeignKey(db_constraint=False)` — PostgreSQL's RI check would need
  UPDATE privilege on the ledger table (FOR KEY SHARE), which the
  runtime role must not hold. Services set it only from a movement
  fetched under lock; ledger immutability means it cannot dangle.
- **Stock counts** freeze exactly one location: a partial unique
  constraint allows one open count per location. Opening snapshots
  per-lot system balances. While open, every stock-affecting operation
  on that location (receipt, transfer in/out, issue, adjustment,
  reversal) is rejected; count-line entry remains allowed. Completion
  re-derives balances, verifies the frozen snapshot, posts all
  variance movements atomically and releases the location; failure
  leaves the count open with no partial postings. Cancellation
  requires `inventory.adjust`, a reason and an audit event, posts
  nothing and releases the freeze. There is no stale-count auto-expiry
  in v1; cancellation is the escape hatch. Completed/cancelled counts
  and lines are immutable.
- **Locking** (documented in `warehousing/services.py`): procurement
  requirement → aggregation batch(es), sorted → delivery → warehouse
  row (warehouse/location lifecycle only, `FOR NO KEY UPDATE`, always
  before its locations) → storage location(s), sorted by `str(pk)` →
  stock header/count row → stock lot(s), sorted. Locations are always
  locked before lots; balances and remaining quantities are recomputed
  after locks within the same transaction, which prevents negative
  stock, over-receipt and lost updates. Warehouse lifecycle locks use
  `FOR NO KEY UPDATE` so they remain compatible with the `FOR KEY SHARE`
  locks taken by stock operations' FK checks on the warehouse row while
  those operations hold location locks. Location/warehouse archival
  evaluates derived balances only after the relevant warehouse and
  location rows are locked. Verified by PostgreSQL concurrency tests
  that prove the contender is blocked via `pg_blocking_pids()` (with a
  `pg_locks` fallback) before the holder is released, including both
  orderings of location-archive vs receipt, warehouse-archive vs
  location-creation, and warehouse-archive vs location-reactivation.
- Permissions: `inventory.view`, `inventory.manage`,
  `inventory.adjust`, `warehouse.view`, `warehouse.manage`, mapped to
  the existing system roles (warehouse officer extended, not
  duplicated); backfilled by data migration.
- Every new tenant-owned table has ENABLE + FORCE RLS with the
  transaction-local tenant policy; runtime role `agriflow_app` keeps
  SELECT/INSERT/UPDATE/DELETE on headers but UPDATE/DELETE are revoked
  on the movement ledger and stock lots. Stock lots additionally have
  an UPDATE/DELETE trigger; the narrow column UPDATE on `updated_at`
  exists solely for PostgreSQL FK row-lock checks.
- Phase 3 guardrails extended: `update_delivery()` rejects changes
  that would reduce a received delivery below quantities already
  receipted against it, and `update_batch()` refuses commodity/unit
  changes when a stock lot references the batch.

## Consequences

Balances and remaining-source quantities are always reconstructible
from the ledger plus source records, giving auditable traceability
lot → receipt → collection/delivery → requirement/producer/batch.
Deferred: reservations, valuation/COGS, unit conversion, lot splitting
or merging, warehouse receipts as financial instruments, logistics,
marketplace, and count auto-expiry. Capacity is advisory in v1.
Transfer reversal stays rejected after downstream movements exist —
even after the downstream operation itself is reversed, because that
reversal movement is also subsequent history; correct the stock with
an adjustment instead.
