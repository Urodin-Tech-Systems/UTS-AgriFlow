# Phase 2 Continuity Handoff (internal)

## Repository and GitHub

- Local: `C:\Users\fortu\UTS\Projects\UTS-AgriFlow`
- GitHub: `https://github.com/Urodin-Tech-Systems/UTS-AgriFlow` (PUBLIC, proprietary UTS IP — no OSS licence; do not change visibility)
- Phase 1: PR-A merged (PR #2, `db74a96`), PR-B merged (PR #3, merge `9aab2a6`).
  `main` protection: PR required, 0 approvals, required checks
  `backend`/`frontend`/`compose-config`, enforce-admins, no force-push/
  deletion/linear-history/code-owner rules; auto-delete head branches ON.
- Merged branches already deleted: `feat/phase0-foundation`,
  `feat/phase1-identity-tenancy-backend`, `feat/phase1-frontend-foundation`.

## Phase 2 branch state

- Branch: `feat/phase2-domain-foundation`, based on `main` @ `9aab2a6`.
- Commits: `9ae2ef9` (backend), `496fb87` (frontend), `e691e92` (RLS grant fix),
  `c42ce43` (docs). Working tree clean at handoff (verify with `git status`).
- PR: https://github.com/Urodin-Tech-Systems/UTS-AgriFlow/pull/4 — open against
  `main`, **left unmerged for review**. CI at `c42ce43`: backend, frontend and
  compose-config all passed (push + pull_request runs).

## Implemented backend capabilities

- `commodities` app: `CommodityCategory`, `Commodity`, `MeasurementUnit`,
  `UnitConversion`, `CommodityGrade`, `QualityAttribute`,
  `CommodityQualityAttribute`. Global, seeded by migration, SELECT-only
  for `agriflow_app` (+REFERENCES for FK lock checks), ENABLE+FORCE RLS
  FOR SELECT. Reads require active membership in an active org.
- `suppliers` app: `Producer`, `ProducerCommodity`,
  `ProductionLocation`, `ProductionRecord` — organisation FK, tenant
  RLS, archived-not-deleted, location-ownership and date validation in
  services. `is_public_profile` defaults False; no public exposure.
- Permissions: `catalogue.view`, `producer.view`, `producer.manage`,
  `production.view`, `production.manage`; system-role templates updated;
  `organizations 0002` backfills existing orgs (temporarily disables RLS
  on `organizations_rolepermission` only).
- API under `/api/v1/`: `catalogue/...` GETs; nested
  `organisations/<id>/producers...` and `.../production-records`.
  `GET /me/organisations` entries gained `is_active`
  (session active org — UX preselection only, never a security input).

## Implemented frontend

- `services/catalogue.ts`, `services/producers.ts`, types in `lib/types.ts`.
- Routes: `/app/catalogue`, `/app/producers`, `/app/producers/[id]`
  (detail reads `?org=`; page wrapped in Suspense).
- AppShell nav gains "Commodity catalogue" and "Producers & suppliers";
  future modules remain disabled "Planned".

## Exact verification commands and results (2026-12-15)

- Backend (venv `apps/backend/.venv/Scripts/python.exe`):
  `ruff check apps/backend` pass; `manage.py check` 0 issues;
  `makemigrations --check --dry-run` clean; spectacular generation 0 errors.
- SQLite pytest: 28 passed, 11 skipped (RLS skipped by design).
- PostgreSQL (host 127.0.0.1:5440), migrate as `agriflow_owner` OK;
  pytest as `agriflow_app` with `RUN_RLS_TESTS=1`: **39 passed in 55.69s**.
- Frontend: ESLint pass; `tsc --noEmit` pass; Vitest **28 passed**;
  `next build` pass (14 routes).
- `docker compose config -q` pass. Docker/PG16/Redis7 healthy;
  host 5432 belongs to unrelated `uts-website-db-1` (untouched);
  ports 8000/3000 belong to unrelated MOVA (untouched).

## Critical implementation notes

- Catalogue FK lock checks by the runtime role need `REFERENCES` on
  catalogue tables; INSERT/UPDATE/DELETE revoked where app is not owner.
  In the pytest DB the app role owns tables, so the migration skips the
  revoke there (FORCE RLS SELECT-only policy still denies writes).
- `transaction=True` RLS test teardowns flush the catalogue seed; the
  catalogue RLS test must remain first in `test_phase2_rls.py`.
- `next.config.mjs` rewrites are baked at build time (`API_ORIGIN`).
- Docker CLI path: `C:\Users\fortu\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`.

## Outstanding limitations / deferred

- No procurement/warehousing/logistics/payments/marketplace/offline/analytics.
- Catalogue is migration-seeded; no catalogue admin write API/UI.
- Browser click-through of Phase 2 pages not performed (no browser
  automation on this machine); HTTP/API and unit evidence only.
- Phase 1 leftovers: production email provider, Redis throttling cache,
  production reverse proxy, Celery workers.

## Recommended next phase

Phase 3: procurement & aggregation foundation (buyer requirements,
collection/delivery records) building on producers, locations and
production records — after Phase 2 PR review/merge. Reconcile
`docs/database/DOMAIN-MODEL.md` aggregation/procurement entities first.

## Important files to inspect next session

- `docs/adr/0012-global-commodity-catalogue-and-producer-domain.md`
- `apps/backend/commodities/`, `apps/backend/suppliers/`
- `apps/backend/organizations/permissions.py`, `migrations/0002_phase2_permissions.py`
- `apps/backend/tests/integration/test_phase2_domain.py`
- `apps/backend/tests/security/test_phase2_rls.py`
- `apps/frontend/services/producers.ts`, `app/app/producers/`
- `docs/development/PHASE2-IMPLEMENTATION-REPORT.md`

## PR #4 review remediation (2026-12-15)

- Base before remediation: `690c706` (PR #4 open, CI green at that head).
- `e641ef4` fix(backend): catalogue reads now enforce `catalogue.view`
  against the active organisation from the server-side session
  (`commodities.services.require_catalogue_access(user, organisation_id)`
  delegates to `organizations.services.require_permission`); all catalogue
  endpoints updated in `commodities/views.py`. Missing/stale/suspended
  context and roles without the permission are denied.
- `d9796d5` fix(backend): `update_producer` clears `is_public_profile`
  when the resulting status is `archived`; regression tests for findings
  1-2 in `tests/integration/test_phase2_domain.py` (`_owner` now switches
  the created organisation active; `_invite_and_accept` helper added).
- `e852e50` fix(frontend): catalogue page and producers list select an
  active organisation (`organisationService.switchTo`) before loading.
- `b6c46ef` fix(frontend): producer detail `run()` returns success;
  location name cleared only after a successful save.
- Verification (actually executed): Ruff/checks/makemigrations pass;
  SQLite pytest **31 passed, 11 skipped**; PostgreSQL pytest as
  `agriflow_app` (`RUN_RLS_TESTS=1`, host port 5440) **42 passed in
  65.71s**; frontend ESLint/TypeScript/Vitest **28 passed**/production
  build pass; `docker compose config -q` pass.
- Documentation commit follows these four commits on the same branch;
  PR #4 remains open and unmerged pending independent re-review.
  Phase 3 must not start until the remediation is re-reviewed.
