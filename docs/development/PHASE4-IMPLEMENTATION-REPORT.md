# UTS AgriFlow — Phase 4 Implementation Report

Inventory & warehousing foundation. Branch:
`feat/phase4-inventory-warehousing`. Base: `main` at
`a453690fad550528d57dec78490cb969ffda6d49` (PR #6 closeout).
Design record: ADR-0014 (`docs/adr/0014-inventory-and-warehousing.md`).
PR #7 is left OPEN and UNMERGED for independent review.

## 1. Delivered functionality

Backend (`warehousing` app; services own all business rules):

- Warehouses/storage locations: per-organisation unique codes,
  archive-not-delete; capacity recorded, not enforced in v1. Location
  archival requires zero derived stock and no open stock count;
  warehouse archival requires all child locations archived and zero
  stock throughout. Archived warehouses reject new locations and
  location reactivation; reactivation is separate and explicit.
- Eligible receipt sources with derived remaining quantities:
  accepted collections and received deliveries not linked to an
  aggregation batch. Partial receipts allowed; cumulative net posted
  receipts per source never exceed the source quantity.
- Stock receipts (exactly one source, DB XOR check) creating exactly
  one `StockLot` each (DB unique constraint), commodity/grade/unit
  fixed at receipt, batch linked for collection receipts. Lots are
  immutable via model guards, revoked runtime UPDATE/DELETE and a
  PostgreSQL trigger (see §7).
- Immutable `InventoryMovement` ledger (DB sign checks); balances
  derived per lot+location, never stored/edited. Runtime UPDATE/
  DELETE revoked on the ledger; model guards refuse edits.
- Transfers (paired movements), issues, adjustments (mandatory
  direction + reason code; `other` requires text; `inventory.adjust`
  permission).
- Stock counts with location freeze (see §3): snapshot on open,
  variance movements on completion, release on completion/cancel.
- Reversals as compensating movements only (§3), idempotent via
  `client_mutation_id`, mandatory reason, audited.
- Derived balances, lot provenance, movement history.
- Phase 3 guardrails: `update_delivery()` rejects reductions below
  receipted quantities; `update_batch()` refuses commodity/unit
  changes when a stock lot references the batch.

API under `/api/v1/organisations/{org}/...`: warehouses, locations,
eligible-sources, stock-receipts (+detail/reversals), stock-balances,
stock-lots (+detail), stock-transfers/issues/adjustments
(+reversals), stock-counts (+detail/lines/complete/cancel),
inventory-movements.

Frontend: `/app/warehouses`, `/app/inventory` (balances, lots,
provenance, history), `/app/inventory/receipts`,
`/app/inventory/operations`, `/app/inventory/counts`. Reuses the
design system, organisation selection and API client; forms clear
only after success; reversals/transitions confirm with reasons;
server errors surface via Alert. AppShell gains active Warehouses
and Inventory entries.

## 2. Security, tenancy, permissions, audit

- All 10 warehousing tables: ENABLE + FORCE RLS, transaction-local
  tenant policy; missing context denies. `agriflow_owner` vs
  `agriflow_app` (NOBYPASSRLS) split preserved. Runtime UPDATE/DELETE
  are revoked on the movement ledger and stock lots; lot immutability
  also has a PostgreSQL trigger (§7).
- Permissions `inventory.view/manage/adjust`, `warehouse.view/manage`
  mapped to existing roles (warehouse officer extended, not
  duplicated) with data-migration backfill
  (`organizations/0004_phase4_permissions`).
- Audit events `inventory.*` for every material mutation; no secrets
  in audit metadata.

## 3. Reversal and freeze rules

Eligibility comes from ledger history, never the current balance
alone: receipt reversal only when the lot contains solely the receipt
movement (replenishment masking is rejected); transfer reversal only
with no subsequent movements on the lot (a later issue — even one that
is itself reversed — blocks it; correct via adjustment); issue and
adjustment-out reversals restore stock when unfrozen; adjustment-in
reversal requires no subsequent movements plus sufficient balance.
Full reversal only, no cascading, originals never edited.
`reversal_of` deliberately has no DB FK constraint
(`db_constraint=False`, migration 0002): PostgreSQL's RI check needs
UPDATE privilege on the ledger (FOR KEY SHARE) that the runtime role
must not hold. Services set it only from locked originals.

Counts: one open count per location (partial unique constraint).
Opening snapshots per-lot balances; while open, receipts, transfers,
issues, adjustments and reversals touching the location are rejected;
completion re-derives balances, verifies the snapshot, posts
variances atomically and releases; failure leaves the count open with
no partial postings. Cancellation needs `inventory.adjust` + reason,
posts nothing. No stale-count auto-expiry in v1.

## 4. Locking strategy

Global order (documented in `warehousing/services.py`): procurement
requirement → aggregation batch(es) sorted → delivery → warehouse row
(warehouse/location lifecycle only, `FOR NO KEY UPDATE`, always before
its locations) → storage location(s) sorted by `str(pk)` → stock
header/count row → stock lot(s) sorted. Operations peek ids unlocked,
lock locations sorted, check freeze, lock header then lots, recompute
balances/remaining after locking in the same transaction. Warehouse
lifecycle locks use `FOR NO KEY UPDATE` so stock operations' FK
`FOR KEY SHARE` checks on the warehouse row remain compatible while
they hold location locks. Archival evaluates derived balances only
after the relevant warehouse and location locks are held.

## 5. Verification actually executed (2026-12-16)

| Gate | Result |
|---|---|
| Ruff format/check | Pass |
| Django `check` | 0 issues |
| `makemigrations --check --dry-run` | No changes |
| SQLite pytest (full) | 53 passed, 30 skipped in 67.74s |
| PostgreSQL pytest as `agriflow_app`, `RUN_RLS_TESTS=1` | 83 passed in 153.70s (Phase 4: 12 integration, 4 RLS, 7 concurrency — executed, not skipped) |
| OpenAPI `spectacular --validate` | Exit 0, 0 errors (13 pre-existing warnings) |
| Frontend ESLint / TypeScript | Pass |
| Frontend Vitest | 34 passed (baseline 31 + 3 contract tests) |
| Frontend production build | Pass; all 5 new routes listed |
| `docker compose config -q` | Pass |
| Health | DB/Redis containers healthy untouched; backend 8001 health 200 on Phase 4 code; frontend 3001 → 200 on new build |

Concurrency tests use independent connections and prove real lock
waits via `pg_blocking_pids()` on backend PIDs (with `pg_locks`
fallback); holders release only after the contender is observed
blocked. Covered: concurrent receipts vs remaining quantity, issues
vs last stock, transfer-vs-issue, receipt-vs-delivery-correction,
concurrent reversals, count-open vs receipt, complete-vs-cancel.
Browser visual QA was **not** performed for Phase 4 pages.

Defects found and fixed during PostgreSQL verification:
`select_related()` + `select_for_update()` on receipt source rows
failed on PostgreSQL ("FOR UPDATE cannot be applied to the nullable
side of an outer join") — sources are now locked as base rows and
relations resolved afterwards. The reversal self-FK privilege issue
above was the second. The RLS test expectation for ledger updates was
corrected to the stronger privilege denial.

## 6. Limitations and deferred scope

No unit conversion, reservations, valuation/COGS, payments,
logistics, marketplace, lot split/merge, capacity enforcement, or
count auto-expiry. Transfer reversal remains rejected once downstream
movements exist. SQLite cannot prove RLS/locking; that evidence is
PostgreSQL-only and reported separately above.

## 7. Independent-review remediation (2026-12-16)

Two findings were remediated on the same PR #7 branch:

1. **Exactly one immutable lot per receipt.** `StockLot.receipt` gained
   `UniqueConstraint(fields=("receipt",), name="unique_lot_per_receipt")`
   (migration `0003_stocklot_unique_per_receipt`, keeping the existing
   FK manager shape). `StockLot.save()` now rejects updates to existing
   rows and `StockLot.delete()` raises `PermissionError`. Migration
   `0004_stocklot_revoke_runtime_mutations` revokes runtime table
   UPDATE/DELETE and adds a PostgreSQL `BEFORE UPDATE OR DELETE` trigger
   rejecting every lot row mutation. PostgreSQL requires UPDATE on at
   least one column for the FK `FOR KEY SHARE` row-lock check when a
   child row (`InventoryMovement`, transfer/issue/adjustment headers or
   `StockCountLine`) references a lot; the migration therefore grants
   column-level UPDATE on the non-business `updated_at` column only,
   while the trigger still denies every actual update. (An initial
   table-level revoke was caught by PostgreSQL child-insert tests and
   replaced with this defense.)
2. **Safe warehouse/location archival lifecycle.** Archiving a location
   rejects nonzero derived stock or an open stock count. Archiving a
   warehouse rejects active child locations or nonzero stock in any
   child location (even if a location row was already archived through
   legacy/direct data). Creating locations under an archived warehouse
   and reactivating a location under an archived warehouse are rejected.
   Reactivating a warehouse does not auto-reactivate locations.
   Lifecycle operations lock the warehouse row first with
   `select_for_update(no_key=True)` and then child locations sorted by
   `str(pk)`, recomputing derived balances only after locks. This order
   avoids deadlocks with stock operations that lock locations and rely
   on implicit FK `FOR KEY SHARE` locks on the warehouse row.

Sequential coverage added in `tests/integration/test_phase4_warehousing.py`
(lot uniqueness/immutability, rejected archival leaves stock usable,
open-count block, warehouse requires archived/empty children, no
auto-reactivation, archived-warehouse creation/reactivation blocks).
RLS coverage added in `tests/security/test_phase4_rls.py` for stock-lot
grants, business-column UPDATE denial, even `updated_at` UPDATE denial
via trigger, and DELETE denial. Deterministic PostgreSQL concurrency
coverage added in `tests/security/test_phase4_concurrency.py` using
existing real backend-PID/`pg_blocking_pids()` holder/contender harness:
location archive vs receipt (both directions), warehouse archive vs
location creation (both directions), and warehouse archive vs location
reactivation (both directions). The `pg_locks` fallback now covers both
storage-location and warehouse tuple locks.

Verification actually executed after remediation (local, 2026-12-16):

| Gate | Result |
|---|---|
| Ruff check | Pass |
| Django `check` | 0 issues |
| `makemigrations --check --dry-run` | No changes |
| Owner migrations on local PostgreSQL | `0003` and `0004` applied OK |
| SQLite pytest (full) | 57 passed, 37 skipped in 93.41s |
| PostgreSQL pytest as `agriflow_app`, `RUN_RLS_TESTS=1` (full, `--create-db`) | 94 passed in 222.25s |
| Phase 4 targeted PostgreSQL RLS + concurrency | 18 passed in 59.38s (5 RLS, 13 concurrency executed, not skipped) |
| OpenAPI `spectacular --validate` | Exit 0, 0 errors (13 pre-existing warnings) |
| `docker compose config -q` | Pass |

Frontend source was unchanged by this remediation; the Phase 4
frontend lint/typecheck/test/build evidence in §5 remains the recorded
baseline. PR #7 remains open and unmerged pending re-review; `main` is
unchanged. No browser visual QA was performed.
