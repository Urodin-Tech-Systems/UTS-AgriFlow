# UTS AgriFlow — Phase 3 Implementation Report

Procurement & aggregation foundation for the initial pilot segment
(commodity traders and aggregators). Branch:
`feat/phase3-procurement-aggregation`. Base: `main` at `6c9b798`
(Phase 2 merged via PR #4). Design record: ADR-0013
(`docs/adr/0013-procurement-and-aggregation-domain.md`) and
`docs/development/PHASE3-DESIGN.md`.

## 1. Delivered functionality

### Procurement (`procurement` app)
- Organisation-owned procurement requirements with human-readable
  references (`REQ-####`), title, required-by date, delivery
  location/district, optional target price per unit with currency
  (default MWK; record-keeping only — no financial commitment),
  notes and lifecycle status.
- Requirement line items: each line references one global catalogue
  commodity, an optional grade, a required quantity and a unit.
  Multi-commodity requirements are modelled as lines rather than
  duplicated requirement records.
- Lifecycle: `draft → open`, `open/partially_fulfilled → cancelled|expired`.
  `partially_fulfilled` and `fulfilled` are **derived** from received
  delivery quantities and cannot be set manually; status is not
  accepted in the generic PATCH payload.
- Sourcing records trace a line to an organisation producer, an
  optional producer production location, quantity/unit/grade, date,
  notes, recording user and status
  (`planned → committed → received`, or `cancelled`). Sourcing is a
  progress record, not a purchase or financial settlement.
- Delivery records against a line, optionally linked to an
  aggregation batch, with quantity/unit/grade, date, location,
  outcome (`received`/`rejected`) and recording user. An accepted
  delivery may never over-fulfil a line; rejected deliveries do not
  count toward fulfilment. Deliveries create no inventory, payment
  or ledger records.

### Aggregation (`aggregation` app)
- Organisation-owned aggregation batches with references
  (`AGG-####`), title, commodity, unit, optional grade, optional
  target quantity, collection location, planned date and lifecycle
  (`planned → open → closed`, or `cancelled`).
- Collection records against an open batch: producer, optional
  production location, commodity, quantity, unit, grade, collection
  date, outcome (`accepted`/`rejected`), recording user and notes.
  `quantity_collected` counts accepted collections only.

### Domain validation (service layer)
- A line's unit is fixed: sourcing, delivery and collection quantities
  must use exactly that unit (no unit conversion in this phase).
- A producer must be linked to the commodity via a Phase 2
  `ProducerCommodity` record; a referenced production location must
  belong to that producer.
- A delivery linked to an aggregation batch requires the batch
  commodity to match the requirement line commodity.
- Quantities are positive `Decimal` values, enforced by serializers,
  model check constraints and services. No floating-point arithmetic
  is used for business quantities.

### Frontend
- `/app/procurement` — organisation-scoped requirement list with
  status filter and a create form (dynamic lines, catalogue
  commodity/unit/grade selects, client-side quantity validation).
- `/app/procurement/[id]` — line fulfilment summary, lifecycle
  actions (with confirmation for cancellation/expiry), sourcing
  records with status advancement, and delivery recording/listing.
  Form fields are cleared only after a successful save.
- `/app/aggregation` — batch list with status filter and create form.
- `/app/aggregation/[id]` — batch summary, lifecycle actions and
  collection recording/listing.
- Navigation updated: Procurement and Aggregation are active
  workspace items; Marketplace, Inventory & warehousing, Logistics
  and Finance remain labelled Planned.
- Typed services (`services/procurement.ts`,
  `services/aggregation.ts`) over the same-origin `/api/v1/` client
  with session cookies and CSRF handling from Phase 1. Form loading,
  empty, error and success states use the Phase 1 design-system
  components.

## 2. Database and API changes

Migrations (owner role):
- `procurement 0001_initial` — requirement, line, sourcing and
  delivery tables; per-organisation unique references; quantity
  check constraints; indexes on organisation/status/date/FKs.
- `aggregation 0001_initial` — batch and collection tables with the
  same conventions.
- `organizations 0003_phase3_permissions` — permission catalogue
  additions and role backfill for existing organisations.

Endpoints (all under `/api/v1/organisations/{organisation_id}/...`):

| Method | Path | Purpose |
|---|---|---|
| GET/POST | `procurement-requirements` | List / create requirements |
| GET/PATCH | `procurement-requirements/{id}` | Retrieve / update (no status) |
| POST | `procurement-requirements/{id}/transitions` | Lifecycle transitions |
| POST | `procurement-requirements/{id}/lines` | Add a line |
| GET/POST | `procurement-requirements/{id}/sourcing-records` | List / create sourcing |
| PATCH | `sourcing-records/{id}` | Update sourcing (incl. status) |
| GET/POST | `procurement-requirements/{id}/deliveries` | List / create deliveries |
| PATCH | `delivery-records/{id}` | Update a delivery |
| GET/POST | `aggregation-batches` | List / create batches |
| GET/PATCH | `aggregation-batches/{id}` | Retrieve / update |
| POST | `aggregation-batches/{id}/transitions` | Lifecycle transitions |
| GET/POST | `aggregation-batches/{id}/collections` | List / create collections |

## 3. Security and tenant isolation
- New permissions: `procurement.view`, `procurement.manage`,
  `aggregation.view`, `aggregation.manage`, following the existing
  catalogue. Defaults: organisation owner/administrator receive all;
  managers and analysts receive both views; procurement officers
  receive procurement view/manage plus aggregation view; field
  agents receive procurement view and aggregation view/manage;
  warehouse and logistics officers receive aggregation view;
  general members receive both views; finance officers receive none
  of the new permissions in this phase. Deny-by-default is preserved.
- Every organisation-scoped request verifies active membership and
  the required permission server-side against the session's active
  organisation; client-supplied organisation IDs are never trusted
  without that verification.
- All six new tenant tables use ENABLE + FORCE Row-Level Security
  with explicit policies via the transaction-local
  `set_config('app.current_org', ..., true)` mechanism from Phase 1.
  Migrations run as `agriflow_owner`; runtime access uses
  `agriflow_app` (LOGIN, NOBYPASSRLS, no DDL). Missing tenant context
  returns no tenant rows and rejects writes.
- Audit events (append-only, no secrets or tokens recorded):
  `procurement.requirement_created/updated/transitioned`,
  `procurement.requirement_line_added`,
  `procurement.sourcing_created/updated`,
  `procurement.delivery_created/updated`,
  `aggregation.batch_created/updated/transitioned`,
  `aggregation.collection_recorded`.
- Requirements remain organisation-private. No public marketplace
  exposure was introduced.

## 4. Verification evidence (actually executed, 2026-12-15)

Environment: PostgreSQL 16 (`agriflow-db-1`, healthy, host port 5440)
and Redis 7 (`agriflow-redis-1`, healthy). The unrelated
`uts-website-db-1` on host port 5432 and MOVA services on ports
8000/3000 were not touched. `docker compose config -q` passes.

Backend (local):
- Ruff: pass. Django system check: 0 issues. Migration consistency
  (`makemigrations --check`): clean.
- OpenAPI generation (drf-spectacular `--validate`): 0 errors;
  8 naming-collision warnings of the same class already present for
  Phase 2 endpoints.
- Migrations applied as `agriflow_owner` on PostgreSQL: OK
  (including `organizations.0003`, `aggregation.0001`,
  `procurement.0001`).
- SQLite pytest: **36 passed, 14 skipped** (RLS tests skip by design
  without PostgreSQL and `RUN_RLS_TESTS=1`).
- PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1`:
  **50 passed in 89.49s**, including the Phase 3 RLS tests
  (cross-tenant read/write/insert denial, missing-context denial,
  ENABLE+FORCE RLS on all six new tables) and cross-tenant/guessed-UUID
  API tests. One initial failure of the missing-context test was a
  test-harness artefact (rollback-wrapped transaction retains the
  transaction-local setting from seeding); the test now clears the
  setting explicitly to establish the missing-context condition.
  Commit `18aa2b9`. Isolation behaviour itself was not changed.

Frontend (local):
- ESLint: pass. TypeScript (`tsc --noEmit`): pass.
- Vitest: **31 passed (7 files)**, including 3 new Phase 3
  service-contract tests in `services/phase3.test.ts`.
- Production Next.js build: pass; includes the four new
  procurement/aggregation routes.

CI: not yet run on GitHub at the time of writing; it runs on the
Phase 3 pull request after push. No CI pass is claimed here.

Browser testing: interactive browser click-through was **not**
performed (no browser-automation harness is available in this
environment, and there is no jsdom component-rendering suite).
Frontend evidence is type checking, service-contract tests,
lint and the production build; backend behaviour is covered by API
integration tests. Browser QA remains outstanding and is not
claimed as E2E.

## 5. Known limitations and deferred work
- No marketplace exposure, negotiations or contracts; requirements
  are organisation-private.
- No payments, settlement, financial ledger, inventory ledger or
  warehousing: deliveries and collections are traceability records,
  and collected/delivered quantities are operational totals, not
  stock balances.
- No unit conversion: quantities must use the line/batch unit.
- No offline synchronisation, logistics/transport, analytics or AI
  recommendations (later phases).
- Catalogue data remains migration-seeded (Phase 2); no catalogue
  admin write API.
- Phase 1 deployment leftovers remain: production email provider,
  Redis-backed throttling cache, production same-origin reverse
  proxy, and Celery workers (background-job tenant context is
  supported by the existing `tenant_context` helper but no workers
  are configured yet).
- Manual status derivation: requirement fulfilment is recomputed
  from received deliveries on each delivery change; historical
  corrections to deliveries are audited updates in this phase.

## 6. Commit history and PR reference
- `2e7a37c` feat(backend): add procurement and aggregation domain with RLS and permissions
- `bc0f8d2` test(backend): add Phase 3 procurement, aggregation and RLS coverage
- `8c68b17` feat(frontend): add procurement and aggregation workflows
- `18aa2b9` test(backend): clear leaked tenant context in missing-context RLS test
- Documentation commit (this report, handoff and status updates) on
  the same branch.

Pull request #5 against `main` is opened from
`feat/phase3-procurement-aggregation` and left unmerged for
independent review.

## 7. PR #5 independent review remediation (2026-12-15)

An independent review of the Phase 3 implementation raised three
integrity findings. All three are corrected on
`feat/phase3-procurement-aggregation` (commits `363ca38` fix,
`fd84cc6` tests, plus this documentation update). No API contract,
RLS policy, database role or tenant-context behaviour was changed,
and no new dependencies were introduced.

### Finding 1 - requirement status after delivery corrections

Root cause: `_recompute_requirement_status()` returned a requirement
to `open` only from `partially_fulfilled`, so a `fulfilled`
requirement stayed fulfilled after its final received delivery was
corrected to `rejected`. Correction: the recomputation derives
`fulfilled` only when every line has received its full quantity,
`partially_fulfilled` when any received quantity remains, and
`open` when no received quantity remains and the requirement was
previously partially fulfilled or fulfilled. Manually controlled
states (`draft`, `cancelled`, `expired`) are preserved and are never
silently reopened; `partially_fulfilled` and `fulfilled` remain
system-derived only and cannot be set through the transitions API.

### Finding 2 - concurrency-safe over-fulfilment protection

Root cause: the received-total check ran without serialising
concurrent delivery writes, so two requests could pass validation
against the same remaining quantity. Correction: a
`_lock_requirement()` helper fetches the parent requirement with
`select_for_update()` inside the existing `tenant_context`
transaction. Delivery creation validates and writes after acquiring
the lock; delivery updates resolve the parent requirement, lock it,
then re-fetch and lock the delivery row before validating, saving
and recomputing status. Requirement transitions and line additions
use the same lock. Lock order is consistent (requirement row first,
then child rows). On SQLite the lock is a no-op and the sequential
tests below cover the logic there.

### Finding 3 - aggregation batch commodity/unit integrity

Root cause: `update_batch()` allowed commodity or unit changes after
collection records or procurement deliveries referenced the batch,
stranding historical records with inconsistent values. Correction:
actual changes to `commodity_id` or `unit_id` are rejected with a
validation error when any `CollectionRecord` or `DeliveryRecord`
references the batch in the same organisation. Re-submitting the
same value remains a no-op, batches without references can still be
changed, and other metadata updates (for example title) continue to
work. Historical records are never rewritten.

### Regression tests added

- `tests/integration/test_phase3_review_remediation.py` (5 tests):
  delivery-correction status recomputation across
  fulfilled/open/partially_fulfilled; cancelled and expired
  requirements are not reopened (corrections rejected with 400);
  sequential create/update over-fulfilment rejection, rejected
  deliveries not consuming capacity, and capacity release on
  rejection; batch commodity/unit changeable before references;
  batch commodity/unit locked after collections and after a
  delivery-only reference, with safe metadata updates preserved.
- `tests/security/test_phase3_rls.py::test_concurrent_deliveries_cannot_overfulfil`
  (PostgreSQL, `transaction=True`): two worker threads on independent
  database connections race to deliver 60 units against a 100-unit
  line. Exactly one succeeds and the other fails validation; the
  received total remains 60. Test-environment note: earlier Phase 2
  transaction tests flush the migrated catalogue seed and the runtime
  role cannot reseed SELECT-only catalogue data, so this test's setup
  re-inserts the minimal catalogue rows as the test-database table
  owner and re-enables (and forces) catalogue RLS immediately after.
  Tenant tables, policies and tenant context are untouched, and the
  production runtime role is not the table owner and cannot perform
  that DDL. The delivery writes themselves execute as `agriflow_app`
  under `RUN_RLS_TESTS=1`.

### Verification actually executed for the remediation (local, 2026-12-15)

- Ruff: pass. Django system check: 0 issues. Migration consistency
  (`makemigrations --check --dry-run`): no changes detected. No new
  migrations were required.
- SQLite pytest: **41 passed, 15 skipped in 72.62s** (RLS/concurrency
  tests skip without PostgreSQL, as designed).
- PostgreSQL migrations as `agriflow_owner`: OK (no migrations to
  apply). PostgreSQL pytest as `agriflow_app` with
  `RUN_RLS_TESTS=1`: **56 passed in 131.74s**, including the new
  concurrency regression test in full-suite ordering. An earlier
  full-suite run failed only the new concurrency test at catalogue
  setup (seed flushed by preceding Phase 2 transaction tests); the
  test setup reseeding described above resolves that harness issue
  without changing application behaviour, and the targeted test then
  passed in isolation (1 passed in 9.68s) before the full-suite pass.
- Frontend (unchanged by this remediation): ESLint pass; TypeScript
  pass; Vitest **31 passed (7 files)**; production Next.js build
  pass, including `/app/procurement`, `/app/procurement/[id]`,
  `/app/aggregation` and `/app/aggregation/[id]`.
- `docker compose config -q`: pass. `agriflow-db-1` (PostgreSQL 16,
  host port 5440) and `agriflow-redis-1` (Redis 7) healthy; unrelated
  containers were not stopped, removed or reconfigured.
- Browser click-through was not performed for this remediation; no
  browser E2E is claimed. CI status on PR #5 is reported separately
  after push and is not claimed from local results.

### Remaining limitations after remediation

- The concurrency guarantee relies on PostgreSQL row locking within
  the tenant transaction; SQLite remains a development fallback only
  (its locking is a no-op) and RLS/concurrency evidence is
  PostgreSQL-only, by design.
- All previously documented Phase 3 limitations remain: no
  marketplace exposure, payments, inventory/warehousing, logistics,
  offline sync or analytics; sourcing is progress traceability, not
  purchase; deliveries and collections create no inventory or
  financial records.

## 8. Final batch-integrity concurrency remediation (2026-12-15)

### Gap identified

Section 7 Finding 3 rejected batch commodity/unit changes when
references already existed, but did not coordinate concurrently
created references:

- `aggregation.services.update_batch()` checked for existing
  collection/delivery references and mutated commodity/unit without
  holding a batch row lock.
- `aggregation.services.create_collection()` read batch
  commodity/unit/status and created a collection without a matching
  batch lock.
- Procurement delivery create/update validated the referenced batch
  commodity/unit from an unlocked read, without a batch lock.

Two transactions could therefore interleave so a collection or
delivery was created against the batch's previous commodity/unit
while the batch was changed underneath it, leaving the reference
with a meaning that conflicts with its batch. Sequential tests
cannot demonstrate protection against this race.

### Locking strategy and lock order

Explicit PostgreSQL `select_for_update()` row locks on the
organisation-scoped aggregation batch row, inside the existing
`tenant_context` transaction — not reliance on foreign-key locking:

- `aggregation/services.py::_lock_batch()` is used by
  `update_batch()` (lock first, then reference check, then change;
  same-value submissions and metadata updates preserved; audit
  behaviour preserved), by `create_collection()` (lock before
  reading status/commodity/unit and before creating the reference),
  and by `transition_batch()` for consistency.
- `procurement/services.py::_lock_batch()` / `_lock_batches()`:
  `create_delivery()` locks the requirement (existing strategy),
  then the batch, then validates against the locked re-fetched
  batch; `update_delivery()` locks the requirement first, then all
  relevant batch rows in deterministic sorted-by-`str(pk)` order
  (current and target batch, plus any batch revealed by the merged
  values after the delivery lock), then the delivery row.

Global lock order (documented in code, never reversed):
**(1) procurement requirement row → (2) aggregation batch row(s),
sorted → (3) delivery row.** Aggregation paths take only the batch
lock and never wait on a requirement or delivery lock afterwards,
so no lock cycle is introduced; multi-batch locking in stable
sorted order avoids deadlock between concurrent delivery moves.
Tenant scoping, delivery-total/over-fulfilment checks and requirement
locking are unchanged in effect. No migrations, API contract changes,
dependencies, inventory, financial effects or unit conversion were
introduced.

### Concurrency regression tests

New `apps/backend/tests/security/test_phase3_batch_concurrency.py`
(PostgreSQL-only: requires `RUN_RLS_TESTS=1` as `agriflow_app`;
fails loudly on SQLite in that mode, skips otherwise). Tests use
`django_db(transaction=True)` with independent threads/connections
(`connections["default"].close()` per thread): a holder transaction
takes the batch `select_for_update()` lock and signals an event, the
contender service call is asserted blocked (alive, no result), then
the holder commits and the contender re-validates against current
values:

1. `test_batch_mutation_vs_collection_creation` — batch mutation
   commits first; concurrent collection creation is rejected and no
   stale collection exists.
2. `test_collection_first_blocks_batch_mutation` — collection
   commits first; blocked `update_batch` commodity change is rejected.
3. `test_batch_mutation_vs_delivery_creation` — batch mutation
   commits first; concurrent delivery creation validates against the
   updated batch and is rejected; no delivery references the batch.

Catalogue reseeding in setup follows the existing Phase 2/3 test-only
workaround (disable→insert→re-enable+force catalogue RLS as test-DB
owner; tenant tables/policies untouched; production role unaffected).

### Verification actually executed (local, 2026-12-15)

- Ruff: pass. Django system check: 0 issues. Migration consistency
  (`makemigrations --check --dry-run`): no changes detected.
- SQLite pytest: **41 passed, 18 skipped** (the 3 new concurrency
  tests skip on SQLite by design; PostgreSQL-only locking/RLS).
- PostgreSQL targeted (`RUN_RLS_TESTS=1`, as `agriflow_app`):
  **7 passed** — the 3 new batch-concurrency tests plus
  `test_phase3_rls.py` (4, incl. the existing over-fulfilment race).
- PostgreSQL full suite as `agriflow_app` with `RUN_RLS_TESTS=1`:
  **59 passed**.
- Frontend (unchanged by this remediation): ESLint pass; TypeScript
  pass; Vitest **31 passed (7 files)**; production Next.js build pass.
- `docker compose config -q` from the repository root: pass (exit 0).
  Unrelated containers/services (MOVA, UTS Website, OpsPilot) were
  not stopped or modified; preview servers on 3001/8001 untouched.
- Browser click-through was not performed; no browser E2E is claimed.
  CI status on PR #5 is reported separately after push and is not
  claimed from local results.

### Remaining limitations

- The guarantee relies on PostgreSQL row locking within the tenant
  transaction; SQLite (`select_for_update()` is a no-op there) remains
  a development fallback only, so correctness evidence is
  PostgreSQL-only, by design.
- All previously documented Phase 3 limitations remain (section 5).

## 9. Deterministic lock-wait concurrency evidence + local service recovery (2026-12-15)

### Backend/frontend startup error: root cause and resolution

Diagnosis (actual server log, not assumption): the backend preview on
8001 was healthy (`GET /api/v1/health/` → 200). The visible startup
error was the frontend preview on 3001 returning HTTP 500 (empty body)
on every route. Its log showed
`Error: Cannot find module './956.js'` from `.next/server/webpack-runtime.js`:
the long-running `next start` process (started 20:14) was serving from
in-memory manifests after `.next` had been overwritten by a later
verification build (21:14/21:53), leaving a mixed, inconsistent build
directory. Resolution: stopped only the AgriFlow frontend preview
process, ran a clean production build, and restarted the preview on
the same port 3001 — `/` and `/login` then returned 200. The backend
preview was also restarted on the same port 8001 (venv
`manage.py runserver 127.0.0.1:8001 --noreload`) with the existing
local PostgreSQL environment as `agriflow_app`, so it serves current
HEAD against PostgreSQL (not SQLite). PostgreSQL and Redis containers
were already healthy and were not recreated.

### Services started/verified and credentials handling

- `agriflow-db-1` (PostgreSQL 16, host 5440) healthy; `agriflow-redis-1`
  healthy (`redis-cli ping` → PONG, `pg_isready` accepting).
- Django check 0 issues and `migrate --check` clean against PostgreSQL
  as `agriflow_app`; live connection confirmed `current_user =
  agriflow_app`, database `agriflow`; `agriflow_app` has
  `rolbypassrls = f` (NOBYPASSRLS). Owner role used only for migrations.
- Backend health endpoint 200; frontend preview 3001 → 200 after restart.
- No `.env` file exists locally (only `.env.example`); credentials
  already configured via Compose defaults were reused as-is. No values
  are recorded here, none were invented or rotated, and no credential
  variable was missing.
- Ports 3000/8000/5432 (unrelated projects) untouched.

### Improved lock-wait observation (test harness only)

Previously the concurrency tests proved blocking only by sleeping
750 ms and checking the contender thread was alive. The harness now
records each thread's `pg_backend_pid()` on its independent connection
and, from a monitoring connection, polls PostgreSQL lock state until
`pg_blocking_pids(contender_pid)` contains the holder pid. This is the
primary and sufficient proof of blocking. If the blocker list does not
identify the holder, the helper falls back to inspecting `pg_locks` for
the contender ungranted tuple lock and the holder granted tuple lock on
the aggregation-batch relation; this is a fallback, not corroboration
performed on every successful poll. The holder is released only
after that database-level evidence; on a bounded 15 s deadline the
test fails explicitly with the last observed state. No production code
was changed by this remediation.

### Both transaction orderings (4 tests)

In `tests/security/test_phase3_batch_concurrency.py`:

1. `test_batch_mutation_vs_collection_creation` — mutation wins;
   blocked `create_collection()` re-validates and is rejected.
2. `test_collection_first_blocks_batch_mutation` — the actual
   `create_collection()` service runs inside an outer tenant
   transaction kept open (service `tenant_context` nested as
   savepoints); the batch mutation contender is observed blocked by
   the holder's pid, then rejected after release because the
   collection references the batch; exactly one consistent collection.
3. `test_batch_mutation_vs_delivery_creation` — mutation wins;
   blocked `create_delivery()` re-validates and is rejected.
4. `test_delivery_first_blocks_batch_mutation` — the actual
   `create_delivery()` service runs inside an outer tenant transaction
   kept open (requirement lock → batch lock → delivery, nested);
   the batch mutation contender is observed blocked by the holder,
   then rejected after release because the delivery references the
   batch; the persisted delivery matches the batch commodity/unit.

Lock order, tenant scoping, RLS, over-fulfilment and audit behaviour
are preserved. No production defect was exposed, so no production
locking logic changed.

### Verification actually executed (local, 2026-12-15)

- Ruff: pass. Django check: 0 issues. `makemigrations --check --dry-run`:
  no changes.
- SQLite pytest: **41 passed, 19 skipped in 50.05s** (the 4 concurrency
  tests and RLS tests skip on SQLite, as designed).
- PostgreSQL targeted concurrency file as `agriflow_app`,
  `RUN_RLS_TESTS=1`: **4 passed in 9.79s** (executed, not skipped).
- PostgreSQL full suite as `agriflow_app`, `RUN_RLS_TESTS=1`:
  **60 passed in 95.52s**.
- Frontend: ESLint pass; TypeScript pass; Vitest **31 passed (7 files)**;
  production build pass.
- `docker compose config -q` from repo root: pass (exit 0). Backend
  health 200; frontend preview 3001 → 200; PG/Redis healthy.
- Browser click-through/visual QA was not performed; no browser QA claimed.

### Remaining limitations

- Concurrency/RLS evidence remains PostgreSQL-only by design (SQLite
  locking is a no-op). All prior Phase 3 limitations remain (section 5).
## 10. Merge closeout and browser smoke QA (2026-12-15)

- PR #5 merged into `main` with a regular merge commit: `2ef7b846e013789361993dd2a3be6f6b8f76164a` (merge of reviewed head `54222b7c90225457aa4b1cc8c41c087dcfebf791`). GitHub Actions passed on the final head: backend, frontend and compose-config; the preceding CI run on the same head also passed all three jobs.
- The local repository was switched to `main`, fetched and fast-forward checked. Local `main` is clean and matches `origin/main` at `2ef7b84`; the merged feature branch was automatically removed remotely.
- Local preview remains available: frontend `http://localhost:3001` and backend `http://localhost:8001`; both returned HTTP 200. PostgreSQL/Redis and unrelated services were left untouched.
- Browser visual smoke checks were performed with Chrome against the running preview: landing, sign-in, registration and password-reset pages at desktop size; sign-in at a true 390×844 mobile viewport. Responsive layout was checked at widths 320, 360, 390, 768, 1024 and 1440 CSS pixels; document width matched viewport width at every size (no horizontal overflow). Form inspection found associated labels for all sign-in and registration inputs, a named password-visibility control, one page `main` landmark and a primary page heading.
- Unauthenticated visits to `/app/procurement` and `/app/aggregation` correctly redirected to sign-in. Authenticated, interactive click-through of procurement and aggregation workflows was **not** performed because no disposable QA account/organisation was provisioned. These screenshots and checks are a public/auth-shell smoke test, not full browser E2E or a complete accessibility audit.
- Phase 3 is merged and implementation/CI review is closed. Before Phase 4 BUILD work, complete authenticated browser QA of the procurement and aggregation screens and their key create/update/transition flows using a disposable local QA organisation; remove its test data afterwards. Do not represent the current smoke checks as full workflow verification.
