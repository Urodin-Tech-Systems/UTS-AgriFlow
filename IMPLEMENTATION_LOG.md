# UTS AgriFlow — Implementation Log

This log records completed work and evidence. Do not record planned work as completed.

## 2026-12-14 — Repository establishment

## 2026-12-14 — Phase 0 engineering foundation (branch `feat/phase0-foundation`)

### Scope (Workstreams A-F; no business modules)
- A: Environment/repo/GitHub audit in `docs/development/ENVIRONMENT-AUDIT-2026-12-14.md`. GitHub verified (fortunembwana, repo/workflow/read:org; repo PUBLIC/main). Python 3.13.15, Node 24 present; Docker Desktop CLI incomplete locally (blocked, documented).
- B: AGF-ARCH-001 v1.1 read completely -> `ARCHITECTURE-ANALYSIS.md`, `UNRESOLVED-QUESTIONS.md` (Q1-Q14).
- C: Domain model + ERD design -> `docs/database/DOMAIN-MODEL.md`, `ERD.md`.
- D: ADRs 0001-0010 in `docs/adr/` (accepted baselines vs Proposed items distinguished).
- E: Django 5.2.20/DRF 3.16.1 skeleton (health + OpenAPI), Next 15/React 19/Tailwind 3.4 shell, docker-compose (Postgres 16/Redis 7, app profile), `.env.example`, Dockerfiles, `LOCAL-SETUP.md`.
- F: CI in `.github/workflows/ci.yml` (backend on real Postgres/Redis; frontend lint/typecheck/test/build; compose-config). No placeholder/skipped checks.

### Validation (local)
- Backend (Python 3.13 venv): `manage.py check` pass; `makemigrations --check` pass; `ruff check` pass; `pytest -q` 1 passed. SQLite fallback locally; PostgreSQL exercised in CI.
- Frontend (local): `npm ci` pass; `eslint` pass (1 warning in postcss config, fixed); `tsc --noEmit` pass; `vitest` 1 passed; `next build` pass (Next 15.5.29, BUILD_ID generated). Compose YAML parses; `docker compose` itself blocked locally (Docker CLI incomplete) and validated in CI.

### Known limitations
- No identity/tenancy/RLS/business code yet. Q1/Q2/Q3/Q4/Q6/Q7/Q9/Q11 unresolved.

### Scope
- Create the initial local project structure.
- Preserve the approved AGF-ARCH-001 v1.1 source.
- Establish project-level engineering guidance and status tracking.

### Evidence
- Source architecture document: `docs/architecture/AGF-ARCH-001_UTS-AgriFlow_Master_Product_Strategy_and_Architecture.md`.
- Repository scaffold and Git initialization: pending verification.
- GitHub organisation repository: pending creation and verification.

### Validation
- No application tests run; no application code exists yet.

## 2026-12-15 — Phase 1 PR-A backend foundation (branch `feat/phase1-identity-tenancy-backend`)

### Scope (backend only; no frontend screens, no business modules)
- Identity (`apps/backend/identity/`): custom UUID user, email `USERNAME_FIELD`, full-email normalisation, registration/login/logout/profile, email verification, password reset (enumeration-safe) + change, CSRF endpoint, hashed single-use expiring tokens (verify 24h / reset 1h), Django password validators, console email backend, IP+email throttling (locmem in dev). Policy: unverified users may log in; organisation creation requires a verified email.
- Organisations (`apps/backend/organizations/`): organisation CRUD + lifecycle (active/suspended/closed), memberships, hashed invitations (72h TTL), 8-permission catalogue + system roles (owner/administrator/manager/etc.), org-scoped RBAC enforced server-side, last-active-owner protection, invitation/role escalation checks, member listing, organisation switching (session active_org_id), org audit listing.
- Tenancy/security (`apps/backend/core/`): transaction-local `tenant_context`/`user_context` via `set_config(..., true)`, append-only `AuditEvent`, tenant middleware (unverified hints only — services always verify membership).
- PostgreSQL RLS: ENABLE + FORCE ROW LEVEL SECURITY with `tenant_isolation` policies on organisations_organisation, organizations_membership, organizations_role, organizations_rolepermission, organizations_membershiprole, organizations_invitation, core_auditevent. Roles `agriflow_owner` (DDL/migrations) vs `agriflow_app` (LOGIN, NOBYPASSRLS, audit INSERT/SELECT only). Missing tenant context denies reads and writes.
- Infra/CI: `POSTGRES_HOST_PORT` parameterised (default 5432); role init script `infrastructure/docker/postgres/init-roles.sh`; CI migrates as owner and tests as `agriflow_app` with `RUN_RLS_TESTS=1`.
- Docs/legal: ADR-0003/0004/0005/0006 Accepted, new ADR-0011 (proprietary IP + design identity), `docs/legal/PROPRIETARY-NOTICE.md`, `docs/legal/THIRD-PARTY-LICENCES.md`; Q1/Q2/Q3/Q11 closed in UNRESOLVED-QUESTIONS. No open-source licence added; repository visibility unchanged.

### Validation (actual runs, 2026-12-15, local Windows/Docker)
- `ruff check .` — pass. `manage.py check` — 0 issues. `makemigrations --check --dry-run` — No changes detected.
- `manage.py spectacular` — exit 0, 0 errors, schema 28,428 bytes; endpoints under `/api/v1/` with request schemas; Swagger UI `/api/v1/docs/`.
- Docker Compose: PostgreSQL 16 healthy on host port 5440 (`POSTGRES_HOST_PORT=5440`; 5432 held by unrelated `uts-website-db-1`, untouched), Redis 7 healthy. `migrate` as `agriflow_owner` — all migrations OK; pg_class confirms ENABLE+FORCE RLS on all 7 tenant tables.
- PostgreSQL pytest as `agriflow_app`, `RUN_RLS_TESTS=1`: **27 passed** (49.37s), including 7 RLS security tests (cross-tenant read ORM+raw SQL, insert/update/delete rejection, missing context, connection-reuse no-leak, own-memberships-only, audit append-only, ENABLE/FORCE assertion, runtime-role NOBYPASSRLS/non-superuser assertions).
- SQLite fallback pytest: **20 passed, 7 skipped** (RLS tests skip without PostgreSQL; they fail if forced with RUN_RLS_TESTS=1 on a non-PostgreSQL backend).
- Frontend: untouched by PR-A; existing frontend CI job unchanged and will run on the PR. Not re-run locally in this task.

### Known limitations
- `main` untouched; branch not pushed (per PR-A instructions) — GitHub Actions evidence pending push/PR.
- Password-reset throttling uses locmem cache (dev/single-process); production needs Redis-backed cache before multi-process deploy.
- Emails use the console/locmem backend in dev; production SMTP/transactional provider (Q-adjacent config) is not wired.
- No Celery worker or background-job tenant context yet (helper exists in core.tenancy; workers are a later phase).
- OpenAPI response bodies are generic objects for service-layer dict responses; request schemas are precise. Response serializers are a future polish item.
- `agriflow_app` has CREATEDB locally for pytest test-database creation; remove in production (documented in init-roles.sh/.env.example).

## 2026-12-15 — Phase 1 PR-A documentation quality revision (branch `feat/phase1-identity-tenancy-backend`)

### Scope (documentation only; no application code, migrations, infrastructure, or tests modified)
- Replaced the previous root-level PR-A report with a public-facing engineering implementation report at `docs/development/PHASE1-PR-A-IMPLEMENTATION-REPORT.md`. All verification evidence preserved exactly: PostgreSQL suite 27 passed in 49.37s as `agriflow_app` with `RUN_RLS_TESTS=1`; SQLite fallback 20 passed / 7 skipped in 32.45s; Ruff, Django checks, and migration consistency pass; OpenAPI generation exit 0 with 0 errors (28,428 bytes); owner migrations and ENABLE+FORCE RLS catalogue confirmed on PostgreSQL 16.
- Added internal continuity record at `docs/development/handoffs/PHASE1-PR-A-CONTINUITY-HANDOFF.md` (repository state, verification commands, environment/port constraints, binding decisions, limitations, and the Phase 1 PR-B specification). The handoff is not linked from README navigation.
- Updated `PROJECT_STATUS.md` (delivery-state wording and report references) and `README.md` (link to the implementation report). Removed the superseded root-level report file `PHASE1_PR_A_AGENT_REPORT.md` (commit `cea977c`) after transplanting its evidence.
- Implementation commits unchanged: `6a35f9f`, `7cd5064`, `eaa4c90`, `70e3d6f`, `1e8c43f`, `24dcafc`, `cea977c` on base `990e21a`. `main` unmodified; nothing pushed.

## 2026-12-15 - Phase 1 PR-B frontend foundation (branch `feat/phase1-frontend-foundation`)

### Scope (frontend only; no backend changes, no business modules)
- Design system: approved AgriFlow tokens as CSS variables in `apps/frontend/app/globals.css` (RGB triples so Tailwind opacity modifiers compile), mapped in `tailwind.config.ts`; semantic success/warning/danger/info token pairs; documented in `docs/design/DESIGN-SYSTEM.md`. Approved muted `#738075` is restricted to meta/placeholder/disabled use; secondary body text uses ink-soft `#55645A` for WCAG AA contrast.
- Reusable components in `apps/frontend/components/ui/` (Button, Input, PasswordInput, FormField, Alert, Card, Badge, LoadingState, EmptyState, PageHeader) and layout components in `apps/frontend/components/layout/` (AppShell, OrganisationSwitcher, AuthShell).
- Same-origin API integration: central client `lib/api.ts` (`/api/v1/`, `credentials: "same-origin"`, CSRF via `GET /auth/csrf` then `X-CSRFToken` header, normalised `ApiError`), typed contract in `lib/types.ts`, services in `apps/frontend/services/`, auth context and route guard in `features/auth/AuthProvider.tsx` using pure decisions in `lib/guards.ts`. No tokens are stored in browser storage.
- Development proxy: `next.config.mjs` rewrites `/api/v1/:path*` to `API_ORIGIN` (default `http://localhost:8000`) and pins `outputFileTracingRoot` to the frontend package. Production requires a same-origin reverse proxy (documented in the design system).
- Pages: landing, login, register, forgot-password, reset-password, verify-email, and protected `/app` workspace (landing, organisations list/create/switch/accept-invitation, organisation detail with members and roles, profile with change-password).
- Vitest configuration now includes `.test.tsx` files and the automatic JSX runtime so components can be server-render tested without new dependencies. No runtime dependencies were added.

### Integration dependency
- PR-B was originally branched from `origin/main` (`990e21a`). PR-A merged to `main` as PR #2 (merge commit `db74a96`); PR-B was then rebased onto updated `origin/main`, preserving both backend and frontend functionality. Full-stack browser verification follows in the integration task.

### Validation (local, from `apps/frontend`)
- `npm.cmd run lint` - pass (exit 0, no findings).
- `npm.cmd run typecheck` - pass (exit 0).
- `npm.cmd run test` - pass: 5 test files, 23 tests passed (api client/CSRF, validation, guards, format, server-rendered UI components).
- `npm.cmd run build` - pass: Next.js 15.5.29 production build, 12 routes generated (10 static, `/app/organisations/[id]` dynamic), BUILD_ID generated. The earlier workspace-root warning was fixed by pinning `outputFileTracingRoot` and does not appear in the final build log.
- Not performed: browser/manual end-to-end verification against a running PR-A backend; recorded as deferred in the PR-B handoff rather than claimed.

### Known limitations
- Backend-dependent flows (real login, organisation switch, invitation acceptance) are unit-tested at the client/logic level only until PR-A merges and a combined local run is performed.
- Invitation acceptance surfaces the backend refusal as presented; PR-A returns 400 on PostgreSQL and 403 on SQLite for a wrong-account token (both documented in PR-A).
- No business modules are implemented; future modules appear in navigation only as disabled "Planned" items.

## 2026-12-15 - Phase 1 integration: PR-A merge and PR-B rebase/verification

### PR-A merge
- PR #2 (`feat/phase1-identity-tenancy-backend` @ `87ab256`) verified OPEN/MERGEABLE with all GitHub Actions checks green (backend, frontend, compose-config), then merged to `main` with merge commit `db74a96d20d8ddeb3acdd27a88ea21d49615e5c2`. Remote `main` verified at `db74a96`.

### PR-B rebase
- `feat/phase1-frontend-foundation` rebased onto updated `origin/main` (`db74a96`). Conflicts only in `PROJECT_STATUS.md` and `IMPLEMENTATION_LOG.md`; both PR-A and PR-B content preserved. Rebased commits: `3655975`, `345362e`, `88632e2`, `91b80ee`, `213772b`. PR-B diff against updated `main` contains frontend and documentation changes only, plus the backend defect fix below (separate commit).

### Full-stack verification (actually executed)
- Environment: PostgreSQL 16 healthy on host port 5440, Redis 7 healthy (Compose). Ports 8000/3000 are held by the unrelated MOVA project on this machine and were left untouched; AgriFlow ran on Django 8001 (`agriflow_app`) and Next.js production 3001 through the same-origin proxy. Synthetic accounts and console-email tokens only.
- Results: CSRF bootstrap 204; register 201; email verification 200; login 200; create two organisations 201; list/switch both directions 200; invitation create 201; wrong-account acceptance rejected 400; correct acceptance 201; member list reflects the joined member; non-member organisation access denied 403; profile update 200; password-reset request enumeration-safe 200 (unknown email identical), confirm 200, login with new password 200; change-password 200; logout 204; unauthenticated `/auth/me` 403.
- Defect found and fixed (`f304603`): role assignment returned HTTP 500 - five `record_audit()` call sites pass `organisation_id=` but `core/audit.py` accepted only `organisation=`. Helper now accepts an `organisation_id` alias; regression test `test_owner_can_assign_and_remove_role` added. After the fix role assignment returns 204.

### Quality gates (re-run after rebase/fix)
- Backend: Ruff pass; Django check 0 issues; migrations as `agriflow_owner` OK, `makemigrations --check` clean; PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1`: 28 passed (41.86s), including RLS security tests.
- Frontend: ESLint pass; TypeScript pass; Vitest 23 passed; production build pass (note: `API_ORIGIN` must be set at build time for `next start` as rewrites are baked into the build manifest; integration used a rebuild with `API_ORIGIN=http://127.0.0.1:8001`). `docker compose config -q` pass. No `localStorage`/`sessionStorage` token usage (grep clean).
- Not performed: interactive browser click-through - the local browser-automation helper failed to start on this machine (`os error 3`); screen-reader/visual QA remains outstanding. HTTP-level evidence above is not claimed as browser E2E.

### Known limitations carried forward
- No Celery workers yet; production email provider, Redis-backed throttling cache, and same-origin reverse proxy for production deployment remain deployment tasks (documented in the PR-A report and PR-B handoff).
- No business modules implemented; Phase 2 planning is the recommended next step after PR-B merges.

## 2026-12-15 - Phase 1 closeout and Phase 2 domain foundation (branch `feat/phase2-domain-foundation`)

### Phase 1 closeout
- PR #3 (frontend foundation) reviewed against merged PR-A `main`: session/CSRF handling, organisation membership and RBAC enforcement, RLS, route protection, and the `record_audit(organisation_id=...)` fix verified in code; CI green (backend/frontend/compose-config). Merged with merge commit `9aab2a6`; local and remote `main` verified at that commit.
- Lightweight `main` protection configured: pull request required, zero approvals, required checks `backend`/`frontend`/`compose-config`, administrators enforced, force pushes and deletions blocked, no linear-history/code-owner/conversation-resolution requirements; `delete_branch_on_merge` enabled.
- Merged branches deleted and verified absent remotely: `feat/phase0-foundation`, `feat/phase1-identity-tenancy-backend`, `feat/phase1-frontend-foundation`.

### Phase 2 scope (commodity traders/aggregators pilot)
- Backend `commodities` app: global catalogue (categories, commodities, measurement units/conversions, grades, quality attributes + per-commodity links), migration-seeded; runtime role SELECT+REFERENCES only under ENABLE+FORCE RLS (FOR SELECT policy; REFERENCES enables FK lock checks).
- Backend `suppliers` app: organisation-owned `Producer`, `ProducerCommodity`, `ProductionLocation`, `ProductionRecord` with tenant RLS, permission checks (`catalogue.view`, `producer.view/manage`, `production.view/manage` added; `organizations 0002` backfill), audit events, archive-not-delete semantics, `is_public_profile` default False.
- Frontend: `/app/catalogue` (search/filter + reference panels), `/app/producers` (org selector, list, create), `/app/producers/[id]` (commodity links, locations, production records); typed services; loading/empty/error/success states.
- ADR-0012 records catalogue/tenant ownership. No procurement, warehousing, logistics, payments, marketplace transactions, offline sync or analytics.

### Validation (actually executed, local 2026-12-15)
- Backend: Ruff pass; Django check 0 issues; `makemigrations --check` clean; OpenAPI generation 0 errors; migrations as `agriflow_owner` on PostgreSQL 16 (host port 5440) OK. SQLite pytest: 28 passed, 11 skipped. PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1`: **39 passed in 55.69s**, including cross-tenant, missing-context, catalogue read-only and ENABLE+FORCE RLS tests.
- Frontend: ESLint pass; TypeScript pass; Vitest **28 passed**; production build pass (14 routes). `docker compose config -q` pass; PostgreSQL/Redis healthy, unrelated containers untouched.
- Defect found and fixed during verification (`e691e92`): tenant FK lock checks against catalogue tables failed for the runtime role; resolved with a REFERENCES grant (no write privileges) plus an owner-aware migration guard for the pytest-owned test database.

### Known limitations
- Interactive browser click-through of Phase 2 pages not performed (no browser automation available on this machine); evidence is API tests, unit/service tests and the production build.
- Catalogue is migration-seeded; no catalogue admin write API yet.
- Phase 1 deployment leftovers remain (email provider, Redis throttling cache, production reverse proxy, Celery workers).

## 2026-12-15 - PR #4 independent review remediation (branch `feat/phase2-domain-foundation`)

- Finding 1 (RBAC): `commodities.services.require_catalogue_access` now takes the session active organisation and delegates to `organizations.services.require_permission(..., "catalogue.view")`; all catalogue endpoints pass `request.session["active_org_id"]`. Frontend catalogue/producers pages select an active organisation before loading. Commits `e641ef4`, `e852e50`.
- Finding 2: `update_producer` clears `is_public_profile` when the resulting status is `archived`. Commit `d9796d5`.
- Finding 3: producer detail `run()` returns a success flag; location name cleared only on success. Commit `b6c46ef`.
- Regression tests (3 new): catalogue allowed for general member, denied for finance officer and logistics officer on all catalogue endpoints, denied for organisation-less user, active-organisation (not any-membership) authorisation for a multi-organisation user, PATCH-archive public-profile clearing.
- Verification actually executed: Ruff/Django checks/makemigrations pass; SQLite pytest 31 passed, 11 skipped; PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1` 42 passed in 65.71s; frontend ESLint/TypeScript/Vitest 28 passed/production build pass; `docker compose config -q` pass.
- PR #4 left open and unmerged pending independent re-review; Phase 3 not started.

## 2026-12-15 - Phase 3 procurement & aggregation foundation (branch `feat/phase3-procurement-aggregation`)

- Backend `procurement` app: `ProcurementRequirement` (`REQ-####`), `RequirementLine`, `SourcingRecord`, `DeliveryRecord`. Requirement fulfilment (`partially_fulfilled`/`fulfilled`) is derived from received deliveries only; accepted deliveries cannot over-fulfil a line; rejected deliveries do not count. Optional target price is record-keeping only (no financial commitments).
- Backend `aggregation` app: `AggregationBatch` (`AGG-####`) and `CollectionRecord` (accepted/rejected); collections only on open batches; `quantity_collected` counts accepted only.
- Domain rules in services: fixed line/batch unit (no conversion in this phase), producer must be commodity-linked, location must belong to producer, delivery↔batch commodity match, positive Decimal quantities (serializer + DB checks). ADR-0013 and `docs/development/PHASE3-DESIGN.md` record the decisions. No inventory, payment or ledger records are created.
- RBAC: `procurement.view/manage`, `aggregation.view/manage` added to the catalogue with an organisations backfill migration (manager/analyst views; procurement officer procurement manage; field agent aggregation manage; warehouse/logistics aggregation view; general member views; finance officer none).
- Tenant isolation: ENABLE+FORCE RLS with explicit policies on all six new tables; migrations as `agriflow_owner`, runtime `agriflow_app` NOBYPASSRLS; transaction-local tenant context; missing context denies. Audit events for requirement/line/sourcing/delivery/batch/collection mutations (no secrets recorded).
- Frontend: procurement list/create and detail (lines, lifecycle, sourcing, deliveries), aggregation list/create and detail (collections), typed services and 3 service-contract tests; navigation activates Procurement and Aggregation (Marketplace, Inventory, Logistics, Finance remain Planned).
- Commits: `2e7a37c` backend domain, `bc0f8d2` backend tests, `8c68b17` frontend workflows, `18aa2b9` RLS missing-context test fix (test-harness transaction-local context leak under rollback; production behaviour unchanged), plus this documentation commit.
- Validation actually executed (local, 2026-12-15): Ruff pass; Django check 0 issues; `makemigrations --check` clean; OpenAPI `--validate` 0 errors (8 naming warnings); owner migrations OK on PostgreSQL 16 (host port 5440). SQLite pytest 36 passed/14 skipped. PostgreSQL pytest as `agriflow_app` with RUN_RLS_TESTS=1: **50 passed in 89.49s**. Frontend ESLint/TypeScript pass, Vitest 31 passed, production build pass. `docker compose config -q` pass; PostgreSQL/Redis healthy; unrelated containers untouched.
- Browser click-through not performed (no browser harness); CI to be observed on PR #5. PR #5 left open and unmerged for independent review; Phase 4 not started.

## 2026-12-15 - Phase 3 PR #5 independent review remediation (branch `feat/phase3-procurement-aggregation`)

- Finding 1: `_recompute_requirement_status()` now returns `fulfilled` (and `partially_fulfilled`) requirements to `open` when no received delivery quantity remains; `draft`/`cancelled`/`expired` are preserved and derived states cannot be set manually. Commit `363ca38`.
- Finding 2: new `_lock_requirement()` helper locks the parent requirement row with `select_for_update()` inside `tenant_context`; applied consistently in delivery creation, delivery updates (parent locked first, then the delivery row), requirement transitions and line additions, with received-total validation after locking in the same transaction. Commit `363ca38`.
- Finding 3: `update_batch()` rejects actual commodity/unit changes when any collection record or procurement delivery references the batch (organisation-scoped); same-value resubmission and metadata updates remain allowed. Commit `363ca38`.
- Regression tests: 5 integration tests in `tests/integration/test_phase3_review_remediation.py` (status recomputation cycle, closed-requirement preservation, sequential over-fulfilment/rejected capacity, batch locking by collections and by delivery-only reference) plus a PostgreSQL two-connection concurrency test in `tests/security/test_phase3_rls.py`. Commit `fd84cc6`.
- Verification actually executed (local, 2026-12-15): Ruff pass; Django check 0 issues; `makemigrations --check` clean; SQLite pytest 41 passed, 15 skipped in 72.62s; PostgreSQL migrations as `agriflow_owner` OK, PostgreSQL pytest as `agriflow_app` with RUN_RLS_TESTS=1: **56 passed in 131.74s** (including the concurrency test in full-suite ordering); frontend ESLint/TypeScript/Vitest 31 passed/production build pass; `docker compose config -q` pass; PostgreSQL (host port 5440) and Redis healthy; unrelated containers untouched. No migrations, API contracts, RLS policies, roles or frontend code were changed by the remediation. Browser click-through not performed; no browser E2E claimed.
- PR #5 left open and unmerged pending independent re-review and CI on the remediation head; Phase 4 not started.

## 2026-12-15 - Phase 3 final batch-integrity concurrency remediation (branch `feat/phase3-procurement-aggregation`)

- Root cause: the earlier batch-integrity fix was sequential-only. `aggregation.services.update_batch()` checked existing collection/delivery references and changed commodity/unit without locking the batch row; `create_collection()` created a reference without a batch lock; procurement delivery create/update validated batch commodity/unit from an unlocked read. Concurrent transactions could leave a collection/delivery whose commodity/unit conflicts with its referenced batch.
- Fix: explicit organisation-scoped batch `select_for_update()` locking inside `tenant_context` — new `_lock_batch()` in `aggregation/services.py` used by `update_batch()` (lock → reference check → change; same-value/metadata updates preserved), `create_collection()` and `transition_batch()`; new `_lock_batch()`/`_lock_batches()` in `procurement/services.py` used by `create_delivery()` and `update_delivery()` (all relevant batches locked in deterministic sorted order, validation against the locked re-fetched batch). Global lock order documented in code: requirement row → batch row(s) sorted → delivery row; aggregation paths take only the batch lock, so no cycle. No migrations, API changes, dependencies, inventory or financial effects.
- Tests: new `apps/backend/tests/security/test_phase3_batch_concurrency.py` (PostgreSQL-only, `RUN_RLS_TESTS=1` as `agriflow_app`, `django_db(transaction=True)`, independent threads/connections with a holder-lock/blocked-contender design): batch mutation vs collection creation, collection-first blocks batch mutation, batch mutation vs delivery creation. SQLite skips these by design (and fails loudly under `RUN_RLS_TESTS=1`).
- Verification actually executed (local, 2026-12-15): Ruff pass; Django check 0 issues; `makemigrations --check --dry-run` clean; SQLite pytest 41 passed, 18 skipped; PostgreSQL targeted (new concurrency tests + `test_phase3_rls.py`) 7 passed; PostgreSQL full suite as `agriflow_app` with `RUN_RLS_TESTS=1`: **59 passed**; frontend ESLint/TypeScript/Vitest 31 passed/production build pass; `docker compose config -q` from repo root pass (exit 0); unrelated containers/services and ports 3001/8001 untouched. Browser click-through not performed; no browser E2E claimed.
- PR #5 left open and unmerged pending independent re-review and CI on the new head; Phase 4 not started.

## 2026-12-15 - Phase 3 deterministic lock-wait evidence and local service recovery (branch `feat/phase3-procurement-aggregation`)

- Backend startup diagnosis: backend preview 8001 health was 200 throughout. The user-visible startup error was the frontend preview on 3001 returning 500 on every route; its log showed `Cannot find module './956.js'` — a stale `next start` process serving in-memory manifests after `.next` was overwritten by a verification build. Resolution: stopped only the AgriFlow frontend preview, clean production build, restarted on 3001 (200 for `/` and `/login`); backend preview restarted on 8001 with the existing local PostgreSQL env as `agriflow_app` (health 200, Django check 0, `migrate --check` clean, live `current_user=agriflow_app`, `rolbypassrls=false`). PostgreSQL/Redis containers were already healthy and were not recreated. No `.env` file exists locally; existing Compose-default credentials were reused unchanged (no values recorded, invented or rotated; no missing credential variables). Unrelated ports/services (3000/8000/5432) untouched. Operational lesson recorded in the handoff: never `next build` over a serving preview's `.next`.
- Test-quality remediation (tests only; no production code changed): the concurrency harness previously slept 750 ms and inferred blocking from thread aliveness. It now records each thread's `pg_backend_pid()`, and a monitoring connection uses `pg_blocking_pids()` as the primary proof that the contender is blocked by the holder. If the blocker list does not identify the holder, `pg_locks` ungranted/granted tuple-lock inspection is used as a fallback diagnostic. The helper fails explicitly on a 15 s deadline; the holder is released only after that evidence. Reference-first coverage now uses the actual `create_collection()` and `create_delivery()` services inside outer tenant transactions held open after the service call (nested savepoints), and new `test_delivery_first_blocks_batch_mutation` completes both orderings for both reference types (4 tests total).
- Verification actually executed (local, 2026-12-15): Ruff pass; Django check 0 issues; `makemigrations --check --dry-run` clean; SQLite pytest 41 passed, 19 skipped in 50.05s; PostgreSQL concurrency file as `agriflow_app` with `RUN_RLS_TESTS=1`: 4 passed in 9.79s (executed, not skipped); PostgreSQL full suite: **60 passed in 95.52s**; frontend ESLint/TypeScript pass, Vitest 31 passed, production build pass; `docker compose config -q` pass; backend health 200; frontend preview 3001 → 200. Browser visual QA not performed.
- PR #5 left open and unmerged pending independent re-review and CI on the new head; Phase 4 not started.
## 2026-12-15 - Phase 3 PR #5 merge and browser smoke closeout

- PR #5 merged using a regular merge commit `2ef7b846e013789361993dd2a3be6f6b8f76164a` from reviewed head `54222b7c90225457aa4b1cc8c41c087dcfebf791`. GitHub Actions run 49642502821 passed backend, frontend and compose-config; preceding run 49642489102 on the same head also passed all three jobs.
- Local repository switched to `main`, fetched and verified clean at the same merge commit. Remote feature branch auto-deleted. Frontend preview 3001 and backend preview 8001 returned HTTP 200; PostgreSQL/Redis and unrelated services were not changed.
- Browser smoke checks: Chrome desktop landing/login/register/forgot-password; true mobile login at 390×844; responsive width checks 320/360/390/768/1024/1440 showed no horizontal overflow. Sign-in/registration inputs had associated labels; password visibility controls had accessible names; main landmark and h1 present.
- Protected procurement/aggregation routes redirected to login when unauthenticated. Authenticated interactive workflow QA remains outstanding; no disposable QA account or organisation was created. This is not full browser E2E or complete accessibility certification.
- Phase 3 closed. Phase 4 BUILD remains gated on authenticated browser QA of procurement and aggregation workflows using disposable local QA data, followed by cleanup.

## 2026-12-16 - Phase 4 inventory & warehousing foundation (branch `feat/phase4-inventory-warehousing`, PR #7)

- Scope (approved decisions D1–D3 + ADR-0014): new `warehousing` app — warehouses/locations, stock receipts (exactly one source; batch-linked deliveries only via accepted collections), one traceable lot per receipt, immutable `InventoryMovement` ledger with derived balances, transfers/issues/adjustments (`inventory.adjust` separate, mandatory reasons), stock counts with one-open-per-location transactional freeze, compensating-movement reversals, provenance and movement history. No valuation, reservations, logistics, payments, marketplace or unit conversion.
- Reversal integrity is ledger-history based, never balance-based: receipt reversal requires an untouched lot (replenishment masking rejected), transfer/adjustment-in reversal requires no subsequent movements, issue/adjustment-out reversal restores stock when unfrozen. Full-only, atomic, audited, idempotent via `client_mutation_id`, no cascading. `reversal_of` uses `db_constraint=False` (migration 0002) because PostgreSQL's RI check would otherwise require UPDATE privilege on the ledger that `agriflow_app` must not hold.
- Locking: requirement → batch(es) sorted → delivery → location(s) sorted → header/count → lot(s) sorted; balances/remaining recomputed after locks in the same transaction. Phase 3 guardrails extended (`update_delivery` receipted floor; `update_batch` lot-reference block).
- Security: ENABLE+FORCE RLS on all 10 new tables; permissions `inventory.view/manage/adjust`, `warehouse.view/manage` backfilled to existing roles (`organizations/0004`); ledger UPDATE/DELETE revoked from `agriflow_app`; `inventory.*` audit events.
- Defects found by PostgreSQL verification and fixed: `select_related()+select_for_update()` on receipt sources (outer-join FOR UPDATE error — now lock base row first) and the reversal self-FK privilege conflict above.
- Verification actually executed (local, 2026-12-16): Ruff pass; Django check 0 issues; `makemigrations --check` clean; SQLite pytest 53 passed/30 skipped in 67.74s; PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1`: **83 passed in 153.70s** (Phase 4 integration 12, RLS 4, concurrency 7 — concurrency proves real waits via `pg_blocking_pids()`/`pg_locks`, executed not skipped); OpenAPI `spectacular --validate` exit 0 (0 errors); frontend ESLint/TypeScript pass, Vitest 34 passed, production build pass (5 new routes); `docker compose config -q` pass; DB/Redis containers healthy and untouched; previews restarted on Phase 4 code (backend 8001 health 200, frontend 3001 → 200). Browser visual QA not performed; no such claim made.
- PR #7 left OPEN and UNMERGED for independent review; `main` untouched; Phase 5 not started.

## 2026-12-16 - Phase 4 PR #7 independent-review remediation (branch `feat/phase4-inventory-warehousing`)

- Code commit `37bcbec` (`fix(warehousing): enforce lot immutability and archival lifecycle`). Scope: `StockLot` uniqueness/immutability and warehouse/location archival lifecycle only; no API/frontend changes, no Phase 5 work.
- Lot uniqueness/immutability: added `UniqueConstraint(fields=("receipt",), name="unique_lot_per_receipt")` (migration `0003`); `StockLot.save()` rejects existing-row updates; `StockLot.delete()` raises `PermissionError`. Migration `0004` revokes runtime table UPDATE/DELETE, adds PostgreSQL `BEFORE UPDATE OR DELETE` immutability trigger, and grants column-level UPDATE on `updated_at` only because PostgreSQL FK `FOR KEY SHARE` checks on referencing child inserts require UPDATE on at least one parent column. An initial table-only revoke failed real child-insert tests on PostgreSQL and was replaced with this defense; integration/RLS tests cover the constraint, model guards, privilege denial, trigger denial, and successful child inserts.
- Archival lifecycle: `update_location` rejects archival with nonzero derived stock or an open stock count; `update_warehouse` rejects archival with active child locations or nonzero stock in any child location (including archived-by-data locations). Archived warehouses reject `create_location` and location reactivation; reactivating a warehouse leaves locations archived for separate reactivation. Warehouse lifecycle uses `_lock_warehouse` (`select_for_update(no_key=True)`) before locking child locations sorted by `str(pk)`, with balances checked after locks. Global lock-order docstring and `pg_locks` fallback were updated for warehouse locks.
- Regression tests: sequential SQLite-compatible integration tests (lot uniqueness/immutability and four lifecycle cases), one PostgreSQL StockLot RLS grant/functional-denial test, and six deterministic PostgreSQL concurrency tests (location archive vs receipt both directions; warehouse archive vs location creation both directions; warehouse archive vs location reactivation both directions) using the existing backend-PID/`pg_blocking_pids()` holder/contender harness.
- Verification actually executed (local, 2026-12-16): Ruff check pass; Django check 0 issues; `makemigrations --check --dry-run` clean; owner migrations `0003`/`0004` applied to local PostgreSQL `agriflow`; SQLite pytest full suite **57 passed/37 skipped in 93.41s**; PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1` and `--create-db` **94 passed in 222.25s** (16 Phase 4 integration, 5 RLS, 13 concurrency executed, not skipped); targeted Phase 4 RLS+concurrency **18 passed in 59.38s**; OpenAPI `spectacular --validate` exit 0 with 0 errors and 13 pre-existing warnings; `docker compose config -q` pass; DB/Redis containers healthy and unrelated containers/services untouched. Frontend source was unchanged by this remediation (prior baseline: lint/tsc clean, Vitest 34, build pass); no preview server was running and no browser visual QA was claimed.
- Docs updated: `docs/adr/0014-inventory-and-warehousing.md`, `docs/development/PHASE4-IMPLEMENTATION-REPORT.md` §7, `docs/development/handoffs/PHASE4-CONTINUITY-HANDOFF.md`, `PROJECT_STATUS.md`, and this log. Branch not yet pushed at the time of this entry; PR #7 remains open/unmerged pending push and CI.


## 2026-12-18 — Phase 6 warehousing verification and hardening (branch `feat/phase6-warehousing-inventory`)

- Branch created from `origin/main` at `64a0141`; Phase 5 branch and PR #9 remain untouched. Phase 4 was already merged to main, so no manual merge was performed.
- Initial Phase 6 RBAC change over-restricted warehouse_officer to catalogue/aggregation viewing. Review against real warehouse duties identified that this removed the only routine stock-handling role; this was corrected before merge.
- Restored the Phase 4 operational permission boundary in the role template: warehouse officers have catalogue.view, aggregation.view, inventory.view, inventory.manage, and warehouse.view. They can receive, issue and transfer stock, perform routine reversals, and create stock counts/record count lines. A manager must complete a count because completion posts variances to the immutable ledger. Officers cannot perform stock adjustments or count variance posting (inventory.adjust), or administer warehouse structures (warehouse.manage); those remain manager responsibilities.
- Added forward migration organizations.0006_restore_warehouse_officer_operations to restore the three operational permissions to existing organisation warehouse-officer roles after migration 0005. Migration 0005 remains in history; 0006 safely repairs its over-restriction.
- Updated Phase 6 PostgreSQL security tests to prove warehouse officers can receive and issue stock and record counts, but cannot complete counts or create adjustments, and updated the Phase 4 permission/audit regression test to enforce the same boundary. Movement/lot immutability and ledger-derived balance tests remain.
- Full backend suite executed in AgriFlow Docker PostgreSQL with `RUN_RLS_TESTS=1`: **99 passed in 229.96s**. The Phase 6 tests assert the PostgreSQL runtime role is `agriflow_app`.
- Backend static checks: Django `check` passed; `makemigrations --check --dry-run` clean; Ruff passed; Docker Compose configuration passed.
- Frontend: upgraded Vitest to 5.1.2, added the PostCSS override and configured Oxc automatic JSX runtime. `npm audit` reports **0 vulnerabilities**; ESLint passed; TypeScript passed; Vitest **34 passed across 8 files**; Next.js production build passed (21 static pages generated).
- Frontend warehousing pages/routes are inherited from the already-merged Phase 4 baseline (`/app/warehouses`, `/app/inventory`, `/app/inventory/receipts`, `/app/inventory/operations`). No additional Phase 6 UI page implementation is claimed in this change set.
- `.dockerignore` excludes local environment files, Git metadata, dependencies, caches and generated outputs from Docker build context. No `.env` contents were read or committed; no live email was sent; no database was reset.
- Git delivery is pending final review/commit/push and draft PR creation. No merge was performed.

## 2026-12-19 - Phase 5 rebase and migration-graph integration

- Rebased feat/phase5-identity-communication onto current origin/main after Phase 6 PR #10 and warehouse-role correction PR #11 merged (fc7db9e).
- The integration exposed two independent organizations migration branches: Phase 5 0005_emaildomain -> 0006_emaildomain_rls, and Phase 6 0005_restrict_warehouse_officer -> 0006_restore_warehouse_officer_operations.
- Added no-op merge migration 0007_merge_phase5_phase6 depending on both leaves. This preserves both migration histories and lets Django apply both branches without altering either migration's operations.
- Verified Django check, makemigrations --check --dry-run, migration plan and Ruff. Full PostgreSQL suite as agriflow_app with RUN_RLS_TESTS=1: **110 passed in 218.42s**.
- Frontend ESLint, TypeScript, Vitest **34 passed**, and Next.js production build passed. Full and production npm audit both report **0 vulnerabilities**. Docker Compose config passed.
- OpenAPI spectacular validation: 0 errors and 13 existing naming warnings.
- Live email remains deferred by the user. DNS TXT verification still requires a controlled domain; authenticated browser walkthrough remains outstanding. No live delivery, DNS verification or browser E2E is claimed.
- Phase 6 PR #10 and the warehouse-officer correction PR #11 are merged. Phase 5 PR #9 remains draft pending rebase push, fresh CI and the external release gates.
