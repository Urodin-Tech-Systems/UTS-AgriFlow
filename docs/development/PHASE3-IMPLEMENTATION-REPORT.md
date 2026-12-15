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
