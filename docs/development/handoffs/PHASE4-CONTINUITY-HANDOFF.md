# Phase 4 Continuity Handoff — Inventory & Warehousing Foundation

Branch `feat/phase4-inventory-warehousing`, PR #7 OPEN/UNMERGED
against `main` (`a453690`). Detailed evidence:
`docs/development/PHASE4-IMPLEMENTATION-REPORT.md`; design: ADR-0014.

## What exists

- `warehousing` Django app (models/migrations 0001–0004, services,
  serializers, views, urls) registered after `aggregation`; URLs
  under `/api/v1/organisations/{org}/...`.
- Permissions backfill `organizations/0004_phase4_permissions`.
- Guardrails in `procurement.services.update_delivery` (receipted
  quantities floor) and `aggregation.services.update_batch` (stock
  lot references block commodity/unit changes).
- Frontend pages `/app/warehouses`, `/app/inventory`,
  `/app/inventory/receipts|operations|counts`; `warehousingService`
  in `services/warehousing.ts`; `useActiveOrganisation` hook.

## Invariants an engineer must preserve

1. Balances are ledger-derived; never store/edit authoritative stock.
   Runtime role has no table UPDATE/DELETE on
   `warehousing_inventorymovement`.
2. `reversal_of` has `db_constraint=False` deliberately (PostgreSQL RI
   FOR KEY SHARE would need ledger UPDATE). Do not "fix" it back
   without solving the privilege conflict.
3. Exactly one `StockLot` per receipt (DB unique constraint); lots are
   immutable after creation. Model guards plus migration 0004's
   PostgreSQL UPDATE/DELETE trigger and revoked runtime grants protect
   lots. The narrow column-level UPDATE on `updated_at` is intentional:
   PostgreSQL FK `FOR KEY SHARE` checks on child inserts require UPDATE
   on at least one parent column; the trigger still rejects every row
   update. Do not remove it without re-solving child FK inserts.
4. Lock order: requirement → batch(es) sorted → delivery → warehouse
   row (lifecycle only, `FOR NO KEY UPDATE`) → location(s) sorted →
   header/count → lot(s) sorted. Locations before lots; recompute after
   locking. See `warehousing/services.py` docstring.
5. Reversal eligibility is ledger-history based (see ADR-0014), not
   balance-based. Unsafe reversal → adjustment, never cascade.
6. One open count per location freezes all stock ops at that location.
7. Batch-linked deliveries are received via accepted collections only.
8. Location archival requires zero derived stock and no open count;
   warehouse archival requires all child locations archived and zero
   stock in every location. Archived warehouses reject location
   creation/reactivation; reactivating a warehouse does not
   auto-reactivate locations. Lifecycle balances are evaluated only
   after warehouse + location locks.

## Verification baseline (2026-12-16, local, post-remediation)

PostgreSQL as `agriflow_app`, `RUN_RLS_TESTS=1`: 94 passed in 222.25s
(16 Phase 4 integration, 5 RLS, 13 concurrency executed, not skipped).
SQLite: 57 passed/37 skipped. Phase 4 targeted RLS + concurrency:
18 passed in 59.38s. Ruff, Django check, `makemigrations --check` pass.
OpenAPI validate exit 0 (0 errors, 13 pre-existing warnings), Compose
config pass. Frontend was untouched by remediation: recorded baseline
is lint/tsc clean, Vitest 34, build pass. No preview was running during
remediation. Local DB `agriflow` on host port 5440 migrated to
warehousing 0004 as `agriflow_owner`; the test database is fresh-created
per `--create-db` run.

## Operational notes

- Never `next build` while the 3001 `next start` preview serves the
  same `.next` (stale-manifest 500s). Stop only the AgriFlow
  frontend preview (node, port 3001), build, restart.
- PostgreSQL-only tests live in `tests/security/test_phase4_rls.py`
  and `test_phase4_concurrency.py`; they must execute (not skip) in
  the `RUN_RLS_TESTS=1` run. Concurrency proof uses
  `pg_blocking_pids()` with a `pg_locks` fallback — never sleeps.
- PostgreSQL plain table revoke of UPDATE on `warehousing_stocklot`
  breaks referencing child inserts (RI `FOR KEY SHARE` requires UPDATE
  on at least one parent column). Keep the narrow column grant +
  immutability trigger from migration 0004, or replace all child FKs if
  the design ever changes; do not simply table-revoke UPDATE.
- No browser visual QA was performed on Phase 4 pages; do not claim it.

## Deferred

Reservations, valuation/COGS, payments, unit conversion, lot
split/merge, capacity enforcement, count auto-expiry, logistics,
marketplace, offline sync, analytics.
