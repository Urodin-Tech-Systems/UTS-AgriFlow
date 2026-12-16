# Phase 4 Continuity Handoff — Inventory & Warehousing Foundation

Branch `feat/phase4-inventory-warehousing`, PR #7 OPEN/UNMERGED
against `main` (`a453690`). Detailed evidence:
`docs/development/PHASE4-IMPLEMENTATION-REPORT.md`; design: ADR-0014.

## What exists

- `warehousing` Django app (models/migrations 0001+0002, services,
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
   Runtime role has no UPDATE/DELETE on `warehousing_inventorymovement`.
2. `reversal_of` has `db_constraint=False` deliberately (PostgreSQL RI
   FOR KEY SHARE would need ledger UPDATE). Do not "fix" it back
   without solving the privilege conflict.
3. Lock order: requirement → batch(es) sorted → delivery → location(s)
   sorted → header/count → lot(s) sorted. Locations before lots;
   recompute after locking. See `warehousing/services.py` docstring.
4. Reversal eligibility is ledger-history based (see ADR-0014), not
   balance-based. Unsafe reversal → adjustment, never cascade.
5. One open count per location freezes all stock ops at that location.
6. Batch-linked deliveries are received via accepted collections only.

## Verification baseline (2026-12-16, local)

PostgreSQL as `agriflow_app`, `RUN_RLS_TESTS=1`: 83 passed.
SQLite: 53 passed/30 skipped. Frontend: lint/tsc clean, Vitest 34,
build pass. OpenAPI validate exit 0. Compose config pass.
Previews: backend 8001 and frontend 3001 healthy on Phase 4 code
(`API_ORIGIN=http://127.0.0.1:8001`, `CSRF_TRUSTED_ORIGINS` set for
3001). Local DB `agriflow` on host port 5440 migrated to warehousing
0002 as `agriflow_owner`.

## Operational notes

- Never `next build` while the 3001 `next start` preview serves the
  same `.next` (stale-manifest 500s). Stop only the AgriFlow
  frontend preview (node, port 3001), build, restart.
- PostgreSQL-only tests live in `tests/security/test_phase4_rls.py`
  and `test_phase4_concurrency.py`; they must execute (not skip) in
  the `RUN_RLS_TESTS=1` run. Concurrency proof uses
  `pg_blocking_pids()` with a `pg_locks` fallback — never sleeps.
- No browser visual QA was performed on Phase 4 pages; do not claim it.

## Deferred

Reservations, valuation/COGS, payments, unit conversion, lot
split/merge, capacity enforcement, count auto-expiry, logistics,
marketplace, offline sync, analytics.
