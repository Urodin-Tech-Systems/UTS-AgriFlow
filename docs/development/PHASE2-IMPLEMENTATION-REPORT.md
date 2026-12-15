# UTS AgriFlow — Phase 2 Implementation Report

**Phase:** Phase 2 — Core Agricultural Domain Foundation
**Branch:** `feat/phase2-domain-foundation` (from `main` @ `9aab2a6`, Phase 1 PR #3 merge)
**Pilot segment:** Commodity traders and aggregators
**Status:** Implemented and verified locally; pull request open for review (not merged).

## 1. Delivered functionality

### Global commodity catalogue (`commodities` app)

Platform-owned reference data with no organisation foreign key:

- `CommodityCategory` — classifications (cereals, legumes, oilseeds,
  roots and tubers, cash crops, other).
- `Commodity` — reusable global definitions referenced by code
  (e.g. `MAIZE`, `SOYBEANS`, `CASSAVA`); organisations never duplicate
  catalogue rows.
- `MeasurementUnit` and `UnitConversion` — units (kg, g, t, L, mL, bag)
  with explicit conversions (optionally commodity-scoped).
- `CommodityGrade` (A/B/C/Ungraded) and `QualityAttribute` with
  per-commodity links (`CommodityQualityAttribute`), extensible beyond
  any single crop.

Seed data is loaded by the owner-run initial migration.

### Organisation-owned producer domain (`suppliers` app)

- `Producer` — organisation-owned producer/supplier profiles
  (kind, display name, contact details, region/district/address,
  lifecycle status). `is_public_profile` defaults to `False`; no
  public exposure is implemented.
- `ProducerCommodity` — links producers to catalogue commodities and
  optional grades, with a primary-commodity flag.
- `ProductionLocation` — structured locations per producer
  (region/district, optional coordinates and size in hectares).
- `ProductionRecord` — basic production information: season, estimated
  quantity + catalogue unit, planted area, planting/harvest dates,
  optional location. A location must belong to the same producer;
  harvest must not precede planting.

Producers and production records are archived (status change), never
hard-deleted, by `DELETE`. Locations referenced by production records
cannot be deleted.

### Frontend

- `/app/catalogue` — category filter and commodity search over the
  global catalogue, plus unit/grade/quality-attribute reference panels.
- `/app/producers` — organisation selector (backed by verified
  membership; switching calls the backend), producer list, and a
  create-profile form. Empty states guide users without organisations.
- `/app/producers/[id]` — profile detail, commodity linking (with
  grade/primary), production-location management, and production-record
  creation/archiving. Loading, empty, success and error states are
  rendered from backend responses; no placeholder data is shown.

## 2. Database and API changes

Migrations:

- `commodities.0001_initial` — catalogue tables, seed data, catalogue
  RLS (see §3).
- `suppliers.0001_initial` — producer-domain tables with tenant RLS.
- `organizations.0002_phase2_permissions` — backfills the new Phase 2
  permissions onto pre-existing system roles.

Permissions added: `catalogue.view`, `producer.view`,
`producer.manage`, `production.view`, `production.manage` (owner and
administrator receive all; field_agent can manage; manager/analyst/
general_member view according to the templates in
`organizations/permissions.py`).

API (all under `/api/v1/`, session-authenticated):

| Endpoint | Methods |
|---|---|
| `catalogue/categories`, `catalogue/units`, `catalogue/grades`, `catalogue/quality-attributes` | GET |
| `catalogue/commodities` (filters: `search`, `category_id`), `catalogue/commodities/<id>` | GET |
| `organisations/<id>/producers` | GET, POST |
| `organisations/<id>/producers/<id>` | GET, PATCH, DELETE (archive) |
| `organisations/<id>/producers/<id>/commodities[/<link_id>]` | POST, DELETE |
| `organisations/<id>/producers/<id>/locations[/<location_id>]` | GET, POST, GET, PATCH, DELETE |
| `organisations/<id>/production-records[/<id>]` | GET, POST, GET, PATCH, DELETE (archive) |

`GET /me/organisations` entries now also carry `is_active` (whether the
organisation is the session's active organisation), which the frontend
uses only to preselect the producers view; the backend re-verifies
membership on every request.

## 3. Security and tenant isolation

- Catalogue tables: `ENABLE` + `FORCE ROW LEVEL SECURITY`, permissive
  `FOR SELECT` policy only. `agriflow_app` receives `SELECT, REFERENCES`
  (REFERENCES permits PostgreSQL FK lock checks when tenant tables
  reference catalogue rows) and `INSERT/UPDATE/DELETE` are revoked
  where the runtime role is not the table owner. Catalogue reads also
  require active membership of an active organisation at the service
  layer.
- Producer-domain tables: `ENABLE` + `FORCE` RLS with a
  `tenant_isolation` policy (`organisation_id = app.current_org`);
  missing tenant context denies reads and rejects writes.
- Every organisation-scoped service verifies active membership and
  permission server-side before entering `tenant_context`; client
  supplied identifiers are never trusted. Cross-organisation producer
  ids resolve as "not found" inside the caller's tenant.
- Mutations write append-only audit events (`producer.created`,
  `producer.commodity_linked`, `production.created`, archives, …)
  without contact PII or secrets in metadata.
- ADR-0012 records the catalogue/tenant ownership decision.

## 4. Verification evidence (actually executed, 2026-12-15)

Local environment: PostgreSQL 16 on host port 5440 and Redis 7 via
Docker Compose (both healthy); unrelated containers untouched.

Backend:

- `migrate` as `agriflow_owner` on PostgreSQL — all migrations OK,
  including catalogue seeding.
- `ruff check apps/backend` — pass.
- `manage.py check` — 0 issues; `makemigrations --check --dry-run` — clean.
- OpenAPI schema generation — 0 errors (new endpoints under `/api/v1/`).
- SQLite fallback pytest — **28 passed, 11 skipped** (RLS tests skip
  without PostgreSQL, by design).
- PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1` —
  **39 passed** in 55.69s, including Phase 2 RLS security tests:
  cross-tenant producer isolation (ORM), missing-context denial,
  catalogue readable-but-not-writable by the runtime role, and
  ENABLE+FORCE assertions for all new tables.

Frontend:

- ESLint — pass. TypeScript (`tsc --noEmit`) — pass.
- Vitest — **28 passed** (6 files; 5 new Phase 2 service tests).
- Production Next.js build — pass; routes `/app/catalogue`,
  `/app/producers`, `/app/producers/[id]` generated.

Infrastructure:

- `docker compose config -q` — pass.

CI: GitHub Actions on PR #4 — `backend`, `frontend` and `compose-config`
all passed (two runs each: push and pull_request events) at head `c42ce43`.

## 5. Known limitations and deferred work

- No procurement, aggregation, warehousing/inventory, logistics,
  payments/settlement, marketplace transactions, offline sync or
  analytics — deliberately out of Phase 2 scope.
- Catalogue data is seed/migration-managed; there is no catalogue
  admin UI or write API yet.
- `ProducerCommodity` allows one grade per producer–commodity link.
- Interactive browser click-through of the new pages was not performed
  in this session (no browser automation available); frontend behaviour
  is covered by unit/service tests, the production build, and the
  backend API tests above.
- Pre-existing Phase 1 limitations remain (production email provider,
  Redis-backed throttling cache, production reverse proxy, Celery
  workers).

## 6. Commit history and PR reference

- `9ae2ef9` feat(backend): Phase 2 commodity catalogue and producer domain with RLS
- `496fb87` feat(frontend): Phase 2 catalogue, producer and production screens
- `e691e92` fix(backend): REFERENCES grant for catalogue FK checks under RLS
- `c42ce43` docs: Phase 2 report, handoff and status updates
- `690c706` docs: record Phase 2 PR reference and CI results
- Pull request: https://github.com/Urodin-Tech-Systems/UTS-AgriFlow/pull/4 — open against `main`, left unmerged for review.

## 7. Independent review remediation (2026-12-15)

An independent review of PR #4 raised three findings; all three are
remediated on `feat/phase2-domain-foundation` (PR #4 left open and unmerged):

1. **Catalogue authorisation (`e641ef4`, `e852e50`).** Catalogue reads
   previously required only any active membership. They now enforce the
   `catalogue.view` permission against the caller's *active* organisation,
   resolved server-side from the session value set by the verified
   switch-organisation flow (`organizations.services.require_permission`:
   active membership, active organisation status, permission check;
   deny-by-default). No client-supplied organisation identifier is trusted.
   Roles without `catalogue.view` (`finance_officer`, `logistics_officer`)
   are now denied; authorisation follows the active organisation, not an
   unrelated membership. The catalogue page and producer list page now
   select an active organisation in the session before loading data.
   Global catalogue ownership and SELECT-only runtime access are unchanged.
2. **Producer archive consistency (`d9796d5`).** `update_producer` now clears
   `is_public_profile` whenever the resulting status is `archived`, matching
   the dedicated archive operation. Regression test covers
   `PATCH {"status": "archived"}` on a previously public profile.
3. **Location form failure handling (`b6c46ef`).** The shared `run()` helper
   now reports success/failure, and the location name is cleared only after
   a successful save; failed requests preserve the entered value and show
   the existing error state.

Regression tests added (3): catalogue permission enforcement for
general member (allowed), finance officer and logistics officer (denied on
all catalogue endpoints), organisation-less user (denied), multi-organisation
active-context behaviour, and PATCH-archive public-profile clearing.

Verification re-executed after remediation (local, 2026-12-15):

- Ruff, Django system checks, migration consistency -- pass.
- SQLite pytest -- **31 passed, 11 skipped** (RLS skipped by design).
- PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1` --
  **42 passed in 65.71s**, 0 skipped.
- Frontend ESLint, TypeScript, Vitest (**28 passed**) and production
  Next.js build -- pass.
- `docker compose config -q` -- pass; PostgreSQL 16 (host port 5440) and
  Redis 7 healthy; unrelated containers untouched.
- GitHub Actions re-run on the pushed remediation head is reported on
  PR #4; no CI result is claimed here before that run completes.
