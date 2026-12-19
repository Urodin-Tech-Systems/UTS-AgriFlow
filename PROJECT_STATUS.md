# UTS AgriFlow — Project Status

**Last updated:** 2026-12-16
**Authoritative architecture:** AGF-ARCH-001 v1.1
**Current phase:** Phase 4 — Inventory & Warehousing Foundation (implemented on `feat/phase4-inventory-warehousing`, PR #7 open for independent review; Phases 1–3 merged to `main`)

## Status summary

| Area | Status | Notes |
|---|---|---|
| Product strategy and architecture | Approved baseline | AGF-ARCH-001 v1.1 |
| Local repository scaffold | Implemented | Phase 0 foundation merged (PR #1, merge commit 990e21a) |
| GitHub organisation repository | Tested and verified | Urodin-Tech-Systems/UTS-AgriFlow PUBLIC/main; gh authenticated as fortunembwana (repo/workflow/read:org) |
| Architecture analysis & ADRs | Implemented | ARCHITECTURE-ANALYSIS.md; docs/adr/0001-0011; UNRESOLVED-QUESTIONS (Q1/Q2/Q3/Q11 closed 2026-12-14) |
| Reproducible development environment | Implemented (local) | Docker Engine 29.10.1 / Compose v5.8.1; PostgreSQL 16 + Redis 7 via Compose healthy. Host port 5432 held by unrelated uts-website-db-1; AgriFlow uses POSTGRES_HOST_PORT=5440 locally |
| CI/CD foundation | Implemented (configured) | .github/workflows/ci.yml: backend owner-migrate + agriflow_app tests with RUN_RLS_TESTS=1 on PostgreSQL; frontend lint/typecheck/test/build; compose-config |
| Domain model and ERD | Implemented (design) | docs/database/DOMAIN-MODEL.md + ERD.md; Phase 1 identity/org subset now coded |
| Market and customer validation | Planned | Required commercial validation gate (Q7 open) |
| Phase 1 identity backend (PR-A) | Tested and verified (local) | Custom UUID user (email USERNAME_FIELD), registration/login/logout/profile, email verification, password reset/change, hashed single-use expiring tokens, console email backend. PG suite as agriflow_app incl. RLS tests; SQLite fallback passes with RLS skipped |
| Organisations, memberships, RBAC (PR-A) | Tested and verified (local) | Organisation CRUD/lifecycle, memberships, hashed invitations, org-scoped roles/permissions, last-owner protection, escalation checks, organisation switching |
| Tenant isolation / RLS (PR-A) | Tested and verified (local) | agriflow_owner (DDL) vs agriflow_app (NOBYPASSRLS runtime); ENABLE+FORCE RLS on 7 tenant tables; transaction-local set_config(..., true); missing context denies; connection-reuse safe |
| Audit logging (PR-A) | Implemented (local) | Append-only AuditEvent (model guard + REVOKE UPDATE/DELETE for agriflow_app); security-sensitive actions recorded without secrets/tokens |
| Proprietary IP / licensing | Implemented | ADR-0011; docs/legal/PROPRIETARY-NOTICE.md; docs/legal/THIRD-PARTY-LICENCES.md. No open-source licence; repository stays PUBLIC |
| API contract (PR-A) | Tested and verified (local) | /api/v1/ URL versioning; drf-spectacular schema generates with 0 errors; Swagger UI at /api/v1/docs/ |
| Phase 1 frontend foundation (PR-B) | Tested and verified (HTTP integration) | Design tokens (#174B35/#287A50/#D9A52E/#F1D78A/#F5F7F2/#202B24/#738075 + semantic colours), auth screens, organisation selection, workspace shell, same-origin proxy. Full-stack HTTP flows verified against merged PR-A 2026-12-15; interactive browser QA outstanding |
| Business modules (marketplace, procurement, subscriptions, etc.) | Deferred | Deliberately not implemented in Phase 1 PR-A |

## Immediate work

1. Push `feat/phase1-frontend-foundation` and open the PR-B pull request (do not merge without review); confirm GitHub Actions green.
2. Phase 1 PR-A implementation report: `docs/development/PHASE1-PR-A-IMPLEMENTATION-REPORT.md`; internal continuity handoff at `docs/development/handoffs/PHASE1-PR-A-CONTINUITY-HANDOFF.md`.
3. Market/customer discovery and pilot validation (commercial gate, section 27) — Q7 remains open.
4. Q4–Q10 and Q12–Q14 remain open per docs/architecture/UNRESOLVED-QUESTIONS.md (storage, payments, pricing, legal, deployment/backup, inventory valuation, offline sync, search).

## Rules for status updates

Use only: Planned, In progress, Implemented, Tested and verified, Blocked, or Deferred. A directory, stub, or documentation heading is not an implemented feature.

## Phase 1 PR-B update (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Design system and reusable UI components | Implemented; component-tested | `docs/design/DESIGN-SYSTEM.md`; tokens in `apps/frontend/app/globals.css` |
| Authentication experience | Tested and verified (HTTP integration) | Register/verify/login/logout/reset/profile exercised through the proxy against merged PR-A; browser click-through outstanding |
| Organisation experience | Tested and verified (HTTP integration) | Create/list/switch/invite (incl. wrong-account rejection)/roles exercised; backend authorizes every request |
| Same-origin API client and CSRF handling | Tested and verified (HTTP integration) | `/api/v1/` prefix via Next rewrite (note: `API_ORIGIN` is baked at production build time); production reverse proxy required |
| Authenticated workspace shell | Implemented | Responsive navigation; future modules disabled Planned items |
| PR-A backend merge to `main` | Tested and verified | Merged PR #2, merge commit `db74a96`; PR-B rebased onto updated `origin/main` |
| Business modules | Deferred | Out of scope for Phase 1 PR-A/PR-B |

Detailed handoff: `docs/development/handoffs/PHASE1-PR-B-CONTINUITY-HANDOFF.md` (internal; not linked from README).

## Phase 1 closeout and Phase 2 update (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Phase 1 PR-B merge | Tested and verified | PR #3 merged (merge commit `9aab2a6`); CI green; `main` synced locally and remotely |
| `main` branch protection | Implemented (configured) | PR required, 0 approvals, required checks `backend`/`frontend`/`compose-config`, enforce-admins, force-push/deletion blocked, no linear-history/code-owner rules; auto-delete head branches enabled |
| Merged branch cleanup | Implemented (verified) | `feat/phase0-foundation`, `feat/phase1-identity-tenancy-backend`, `feat/phase1-frontend-foundation` deleted locally and remotely; only `main` remains remotely |
| Phase 2 commodity catalogue | Tested and verified (local) | Global catalogue (categories, commodities, units/conversions, grades, quality attributes), migration-seeded, SELECT-only runtime role under FORCE RLS; ADR-0012 |
| Phase 2 producers & production | Tested and verified (local) | Organisation-owned producers, commodity links, locations, production records; tenant RLS + permission checks; archived-not-deleted |
| Phase 2 frontend | Implemented; unit-tested | `/app/catalogue`, `/app/producers`, `/app/producers/[id]`; browser click-through outstanding |
| Procurement, warehousing, logistics, payments, marketplace transactions, offline sync, analytics | Deferred | Later phases |

Phase 2 report: `docs/development/PHASE2-IMPLEMENTATION-REPORT.md`.
Internal handoff: `docs/development/handoffs/PHASE2-CONTINUITY-HANDOFF.md`.

## Phase 2 PR #4 review remediation (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Catalogue `catalogue.view` enforcement | Tested and verified (local) | Enforced against the active organisation from the server-side session on all catalogue endpoints; finance/logistics officers and organisation-less users denied; multi-organisation active-context test added |
| Producer archive consistency | Tested and verified (local) | PATCH to `archived` now clears `is_public_profile`, matching the archive operation |
| Producer location form | Implemented; lint/type/build verified | Location name cleared only after a successful save |
| PR #4 | Open, unmerged | Awaiting independent re-review and CI on the remediation head; Phase 3 not started |

Local verification: PostgreSQL pytest as `agriflow_app` 42 passed; SQLite 31 passed/11 skipped; frontend lint/TypeScript/Vitest 28/build pass.

## Phase 3 procurement & aggregation update (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Procurement requirements, lines, sourcing, deliveries | Tested and verified (local) | `procurement` app; derived fulfilment from received deliveries; no over-fulfilment; sourcing is progress traceability, not purchase/settlement. ADR-0013 |
| Aggregation batches and collections | Tested and verified (local) | `aggregation` app; accepted collections totalled; batch commodity/unit rules enforced |
| RBAC (`procurement.*`, `aggregation.*`) | Tested and verified (local) | Catalogue + backfill migration; finance officer has neither; deny-by-default preserved |
| Tenant isolation / RLS | Tested and verified (local) | ENABLE+FORCE RLS on 6 new tables; PostgreSQL suite as `agriflow_app` (RUN_RLS_TESTS=1): 50 passed; SQLite: 36 passed/14 skipped |
| Frontend workflows | Implemented; unit-tested | `/app/procurement`, `/app/procurement/[id]`, `/app/aggregation`, `/app/aggregation/[id]`; ESLint/TypeScript/Vitest 31/build pass. Interactive browser QA outstanding |
| Marketplace, payments, inventory/warehousing, logistics, offline sync, analytics | Deferred | Later phases; requirements are organisation-private |
| Phase 3 PR | Open, unmerged | PR #5 from `feat/phase3-procurement-aggregation`; CI runs on GitHub after push |

Phase 3 report: `docs/development/PHASE3-IMPLEMENTATION-REPORT.md`.
Internal handoff: `docs/development/handoffs/PHASE3-CONTINUITY-HANDOFF.md`.

## Phase 3 PR #5 review remediation update (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Delivery-correction status recomputation | Tested and verified (local) | Fulfilled requirements reopen when no received quantity remains; cancelled/expired preserved; derived states remain non-manual |
| Concurrency-safe over-fulfilment | Tested and verified (PostgreSQL, local) | Parent requirement row locked with `select_for_update()` in delivery create/update, transitions and line addition; two-connection race test passes as `agriflow_app` |
| Aggregation batch commodity/unit integrity | Tested and verified (local) | Changes rejected once collections or deliveries reference the batch; safe metadata updates preserved |
| Phase 3 PR | Open, unmerged | PR #5 remediation head pushed for re-review; Phase 4 not started |

Local verification: PostgreSQL pytest as `agriflow_app` (RUN_RLS_TESTS=1) 56 passed; SQLite 41 passed/15 skipped; frontend ESLint/TypeScript/Vitest 31/build pass. See `docs/development/PHASE3-IMPLEMENTATION-REPORT.md` section 7.

## Phase 3 final batch-integrity concurrency remediation (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Batch row-lock coordination | Tested and verified (PostgreSQL, local) | `update_batch`, `create_collection`, delivery create/update and batch transitions all lock the organisation-scoped batch row (`select_for_update()`) before reading/checking commodity/unit; lock order requirement → batch(es) sorted → delivery |
| Batch-integrity concurrency tests | Tested and verified (PostgreSQL, local) | 3 new two-connection tests in `tests/security/test_phase3_batch_concurrency.py`: mutation vs collection, collection-first blocks mutation, mutation vs delivery |
| Phase 3 PR | Open, unmerged | PR #5 `feat/phase3-procurement-aggregation` pushed for re-review/CI; Phase 4 not started |

Local verification: PostgreSQL pytest as `agriflow_app` (RUN_RLS_TESTS=1) 59 passed (targeted batch-concurrency + RLS subset: 7 passed); SQLite 41 passed/18 skipped; frontend ESLint/TypeScript/Vitest 31/build pass; `docker compose config -q` pass. See `docs/development/PHASE3-IMPLEMENTATION-REPORT.md` section 8.

## Phase 3 deterministic lock-wait evidence + service recovery (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Local preview recovery | Verified (local) | Frontend 3001 500 root cause: stale `next start` manifests after `.next` rebuild (`MODULE_NOT_FOUND ./956.js`); clean build + restart on 3001 → 200. Backend 8001 health 200 (restarted on current HEAD, PostgreSQL as `agriflow_app`). PG/Redis containers untouched, healthy |
| Deterministic PostgreSQL lock-wait tests | Tested and verified (PostgreSQL, local) | Sleep-based blocking check replaced with `pg_backend_pid()` and `pg_blocking_pids()` as primary lock-wait proof, with `pg_locks` tuple inspection as fallback; both orderings for collections and deliveries via actual services (4 tests, executed not skipped) |
| Phase 3 PR | Merged | PR #5 merged as `2ef7b84`; authenticated browser workflow QA remains the final pre-Phase-4 gate |

Local verification: PostgreSQL pytest as `agriflow_app` (RUN_RLS_TESTS=1) 60 passed (concurrency file alone: 4 passed); SQLite 41 passed/19 skipped; frontend ESLint/TypeScript/Vitest 31/build pass; `docker compose config -q` pass; backend health 200; frontend 3001 → 200. See `docs/development/PHASE3-IMPLEMENTATION-REPORT.md` section 9.
## Phase 3 merge closeout (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| PR #5 Phase 3 implementation | Merged | Regular merge commit `2ef7b846e013789361993dd2a3be6f6b8f76164a`; reviewed head `54222b7` |
| Required GitHub CI | Passed | Backend, frontend and compose-config all green on final head (two successful runs) |
| Local main | Synced and clean | Matches `origin/main` at `2ef7b84`; feature branch auto-deleted remotely |
| Local preview | Healthy | Frontend 3001 and backend 8001 returned HTTP 200; PostgreSQL/Redis untouched |
| Browser smoke QA | Partially completed | Desktop public/auth pages and true mobile login; responsive widths 320–1440 no horizontal overflow; auth inputs labelled. Authenticated workflow click-through remains outstanding |
| Phase 4 BUILD | Not started | Complete authenticated procurement/aggregation browser QA with disposable local QA organisation first |

See `docs/development/PHASE3-IMPLEMENTATION-REPORT.md` §10 and `docs/development/handoffs/PHASE3-CONTINUITY-HANDOFF.md` §14.

## Phase 4 inventory & warehousing update (2026-12-16)

| Area | Status | Notes |
|---|---|---|
| Warehousing domain (warehouses, locations, receipts, lots) | Tested and verified (local) | One lot per receipt; batch-linked deliveries receivable only via accepted collections; partial receipts with derived remaining quantities |
| Immutable movement ledger & derived balances | Tested and verified (local) | DB sign checks; runtime UPDATE/DELETE revoked on ledger; balances never stored |
| Transfers, issues, adjustments | Tested and verified (local) | `inventory.adjust` separate with mandatory reason codes |
| Reversals (compensating movements) | Tested and verified (local + PostgreSQL concurrency) | Ledger-history eligibility (no replenishment masking, no downstream-movement reversals); idempotent, audited, no cascading |
| Stock counts with location freeze | Tested and verified (local + PostgreSQL concurrency) | One open count per location; snapshot-verified completion; cancel releases without postings |
| RLS / permissions / audit | Tested and verified (PostgreSQL) | ENABLE+FORCE RLS on all 10 new tables; new permissions backfilled; `inventory.*` audit events |
| Phase 3 guardrails | Tested and verified (local) | `update_delivery` receipted-quantity floor; `update_batch` blocked by stock-lot references |
| Frontend workflows | Implemented; unit-tested | `/app/warehouses`, `/app/inventory` (+receipts/operations/counts); browser visual QA not performed |
| PR #7 | Open, unmerged | Awaiting independent review and CI; `main` untouched |

Local verification: PostgreSQL pytest as `agriflow_app` (RUN_RLS_TESTS=1) 83 passed in 153.70s (12 Phase 4 integration + 4 RLS + 7 concurrency executed); SQLite 53 passed/30 skipped; frontend ESLint/TypeScript pass, Vitest 34 passed, production build pass; OpenAPI validate exit 0; `docker compose config -q` pass. See `docs/development/PHASE4-IMPLEMENTATION-REPORT.md` and ADR-0014.

## Phase 4 PR #7 review remediation (2026-12-16)

| Area | Status | Notes |
|---|---|---|
| One immutable `StockLot` per receipt | Tested and verified (local) | DB unique constraint migration `0003`; model save/delete guards; runtime lot UPDATE/DELETE revoked plus PostgreSQL immutability trigger in migration `0004` (narrow column UPDATE on `updated_at` retained for FK `FOR KEY SHARE` checks) |
| Safe warehouse/location archival lifecycle | Tested and verified (local + PostgreSQL concurrency) | Location archive requires zero derived stock and no open count; warehouse archive requires all children archived and zero stock; archived warehouse blocks location creation/reactivation; no auto-reactivation; warehouse-row `FOR NO KEY UPDATE` lock ordered before sorted child-location locks |
| Regression coverage | Tested and verified (local) | Sequential lifecycle/immutability integration tests, stock-lot PostgreSQL grant/trigger denial tests, and deterministic concurrency races for archive vs receipt, warehouse archive vs location creation, and warehouse archive vs location reactivation (both directions each) |
| PR #7 | Open, unmerged | Remediation commits ready on branch; push and CI pending at time of recording; `main` untouched |

Local verification: PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1`: **94 passed in 222.25s** (16 Phase 4 integration, 5 RLS, 13 concurrency executed); SQLite **57 passed/37 skipped** in 93.41s; Ruff, Django check and `makemigrations --check` pass; owner migrations `0003`/`0004` OK; OpenAPI validate exit 0 (0 errors, 13 pre-existing warnings); `docker compose config -q` pass. Frontend untouched by this remediation. See `docs/development/PHASE4-IMPLEMENTATION-REPORT.md` §7 and ADR-0014.


## Phase 6 warehousing verification (2026-12-18)

| Area | Status | Evidence |
|---|---|---|
| Branch isolation | Complete locally | `feat/phase6-warehousing-inventory` based on `origin/main` `64a0141`; Phase 5 branch and PR #9 untouched |
| Warehouse-officer RBAC | Corrected | Officers have catalogue.view, aggregation.view, inventory.view, inventory.manage and warehouse.view. They can receive, issue and transfer stock, and create/record stock counts. Managers retain inventory.adjust (count completion/variance posting and adjustments) and warehouse.manage. Migration 0006 restores the operational permissions removed by 0005. |
| Migrations | Applied | 0005 records the initial restriction; 0006_restore_warehouse_officer_operations restores officer stock operations; no migration drift. |
| Phase 6 tests | Passed | Five PostgreSQL tests cover operational officer RBAC, permitted receipt/issue/count capture, denied count completion and adjustments, movement/lot immutability and ledger-derived balances |
| Full backend suite | Passed | PostgreSQL `RUN_RLS_TESTS=1`: **99 passed in 229.96s** as `agriflow_app` |
| Backend quality checks | Passed | Django check, Ruff, migration drift check, Docker Compose config |
| Frontend | Passed | ESLint, TypeScript, Vitest **34/34**, production Next.js build |
| Dependency security | Passed | `npm audit`: **0 vulnerabilities** after Vitest 5.1.2 and PostCSS override |
| Frontend scope | Inherited from Phase 4 | Warehouses, inventory, receipts and operations routes already exist in `origin/main`; no new Phase 6 UI pages claimed |
| Documentation | Updated | This status and `IMPLEMENTATION_LOG.md` record the actual work and evidence |
| GitHub delivery | Merged | Phase 6 PR #10 and warehouse-officer correction PR #11 merged to main; latest merge fc7db9e |

Phase 6 and the warehouse-officer correction are merged to main. No live email was sent, no environment secrets were read or committed, and no database was reset.

## Phase 5 integration closeout (2026-12-19)

| Area | Status | Evidence |
|---|---|---|
| Rebase onto current main | Complete locally | Phase 5 branch rebased onto fc7db9e (Phase 6 plus warehouse-role correction); Phase 5 implementation retained |
| Organisation migration graph | Corrected | Added no-op 0007_merge_phase5_phase6 depending on 0006_emaildomain_rls and 0006_restore_warehouse_officer_operations; resolves the two independent Phase 5/6 migration leaves |
| Backend | Passed | PostgreSQL RUN_RLS_TESTS=1: **110 passed in 218.42s** as agriflow_app |
| Backend quality | Passed | Django check, makemigrations --check --dry-run, migration plan and Ruff |
| Frontend | Passed | ESLint, TypeScript, Vitest **34/34**, Next.js production build |
| Dependency security | Passed | Full and production npm audit: **0 vulnerabilities** |
| Compose | Passed | docker compose config --quiet |
| External release gates | Deferred | Live email remains explicitly deferred; DNS TXT requires a controlled domain; authenticated browser walkthrough remains outstanding |
| GitHub delivery | Pending | Rebased branch requires push and fresh CI; PR #9 remains draft and unmerged |

Phase 5 is the next closeout item before planning a new feature phase. Do not claim live email, DNS ownership verification or authenticated browser E2E until those checks are actually completed.
