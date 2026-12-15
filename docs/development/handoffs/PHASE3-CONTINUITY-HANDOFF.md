# Phase 3 Continuity Handoff (internal)

## 1. Repository and branch state
- Repository: `C:\Users\fortu\UTS\Projects\UTS-AgriFlow`
- GitHub: `https://github.com/Urodin-Tech-Systems/UTS-AgriFlow` (public visibility; proprietary UTS IP — never add an open-source licence)
- Branch: `feat/phase3-procurement-aggregation`, branched from `main` at `6c9b798` (PR #4 Phase 2 merged).
- PR #5 against `main`: opened from this branch, left **unmerged** for independent review. Phase 4 not started.
- Commits: `2e7a37c` (backend domain/RLS/permissions), `bc0f8d2` (backend tests), `8c68b17` (frontend workflows), `18aa2b9` (RLS test-context fix), plus the documentation commit carrying this handoff.
- Working tree: clean after the documentation commit (verify with `git status`).

## 2. Implemented backend capabilities
- Apps: `apps/backend/procurement`, `apps/backend/aggregation` (registered in `config/settings.py` + `config/urls.py`).
- Models: `ProcurementRequirement` (`REQ-####`), `RequirementLine`, `SourcingRecord`, `DeliveryRecord`; `AggregationBatch` (`AGG-####`), `CollectionRecord`. UUID PKs, organisation FKs, `Decimal` quantities, quantity>0 checks, per-org unique references.
- Rules: line unit fixed (no conversion); producer must link to commodity (`ProducerCommodity`); location must belong to producer; requirement partially/fulfilled derived from received deliveries only; accepted deliveries cannot over-fulfil; sourcing only on open/partially requirements; collections only on open batches; delivery↔batch commodity must match. No inventory/financial records created.
- Services follow the Phase 2 pattern (`require_permission` → `tenant_context` → `record_audit`, dict serializers with computed delivered/remaining/collected).
- Permissions (`organizations/permissions.py`, backfill `0003_phase3_permissions`): `procurement.view/manage`, `aggregation.view/manage`. Finance officer: none. See implementation report §3.
- Audit events listed in `docs/development/PHASE3-IMPLEMENTATION-REPORT.md` §3.

## 3. API surface (all `/api/v1/organisations/{org}/...`)
`procurement-requirements` GET/POST, `/{id}` GET/PATCH (no status), `/{id}/transitions` POST, `/{id}/lines` POST, `/{id}/sourcing-records` GET/POST, `sourcing-records/{id}` PATCH, `/{id}/deliveries` GET/POST, `delivery-records/{id}` PATCH; `aggregation-batches` GET/POST, `/{id}` GET/PATCH, `/{id}/transitions` POST, `/{id}/collections` GET/POST.

## 4. Frontend capabilities
- Pages: `/app/procurement`, `/app/procurement/[id]`, `/app/aggregation`, `/app/aggregation/[id]` (org selector pattern copied from producers; form fields cleared only on successful save via the boolean `run()` pattern).
- Services: `apps/frontend/services/procurement.ts`, `services/aggregation.ts`; types appended in `lib/types.ts`; contract tests in `services/phase3.test.ts`.
- `AppShell` nav: Procurement + Aggregation active; Marketplace/Inventory/Logistics/Finance remain Planned.

## 5. Environment facts (do not re-discover)
- Docker CLI is not on PATH: `C:\Users\fortu\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`.
- PostgreSQL 16 on host **5440** (`agriflow-db-1`), Redis 7 on 6379, both healthy. Host 5432 belongs to unrelated `uts-website-db-1` — never stop/remove. Ports 8000/3000 belong to unrelated MOVA — never disturb.
- Backend venv: `apps/backend/.venv/Scripts/python.exe`. Git/gh/docker/npm generally need escalated execution; approvals can time out — retry once.
- PowerShell scripts are disabled: use `npm.cmd`.
- Long commands: session polling (`write_stdin`) is unreliable. Write a temp `.ps1` in repo root, run it via escalated `Start-Process powershell -File ... -WindowStyle Hidden`, poll the log file in `$env:TEMP`, and delete temp scripts before committing.
- PostgreSQL test env (put in temp script, not inline): `RUN_RLS_TESTS=1 POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5440 POSTGRES_DB=agriflow POSTGRES_USER=agriflow_app POSTGRES_PASSWORD=change-me-app-dev-only`. Migrate as `agriflow_owner` / `change-me-owner-dev-only` (placeholders from `.env.example`).
- RLS caveat: `test_catalogue_readable_but_not_writable_by_app_role` must stay first in `tests/security/test_phase2_rls.py`. Phase 3 RLS tests use plain `django_db`; the missing-context test explicitly clears `app.current_org` etc. because the rollback transaction retains the seeding context (fixed in `18aa2b9` — do not "simplify" it away).

## 6. Verification evidence (actually executed, 2026-12-15)
- Backend: Ruff pass; Django check 0 issues; `makemigrations --check` clean; OpenAPI `--validate` 0 errors (8 naming warnings, pre-existing class); owner migrations OK on PG.
- SQLite pytest: 36 passed, 14 skipped.
- PostgreSQL pytest as `agriflow_app`, `RUN_RLS_TESTS=1`: **50 passed in 89.49s**.
- Frontend: ESLint pass; TypeScript pass; Vitest **31 passed (7 files)** incl. 3 new Phase 3 service-contract tests; production build pass (4 new routes).
- `docker compose config -q` pass; PG/Redis healthy.
- Browser click-through NOT performed (no browser harness/jsdom suite). Do not claim browser E2E for Phase 3.
- CI: runs on PR #5 after push; check with `gh pr checks 5`. Update handoff/report if CI requires fixes.

## 7. Outstanding limitations / deferred
- No marketplace, payments, inventory/warehousing, logistics, offline sync, analytics. Requirements are org-private.
- No unit conversion (line/batch unit only). Target price is record-keeping only.
- Catalogue still migration-seeded; no admin write API.
- Phase 1 leftovers: email provider, Redis throttling cache, production reverse proxy, Celery workers (none configured; `tenant_context` helper is ready for jobs).
- Q4–Q10, Q12–Q14 remain open per `docs/architecture/UNRESOLVED-QUESTIONS.md`.

## 8. Binding decisions (do not reopen)
- Django session auth, HttpOnly cookies, CSRF; OIDC-ready boundary deferred.
- App authz + PostgreSQL RLS (ENABLE+FORCE), transaction-local `set_config(..., true)`, missing context denies, `agriflow_owner` DDL vs `agriflow_app` NOBYPASSRLS runtime.
- URL versioning `/api/v1/`; new version only for breaking changes.
- Pilot segment: commodity traders/aggregators. Proprietary; public repo visibility retained; no OSS licence.
- ADR-0013 governs the Phase 3 domain split (`procurement` vs `aggregation` apps; sourcing ≠ purchase; deliveries ≠ inventory).

## 9. Next task (after PR #5 independent review/merge)
Phase 4 scoping per `AGF-ARCH-001` and open questions — do not start until PR #5 is reviewed and merged. First inspect files: `docs/adr/0013-procurement-and-aggregation-domain.md`, `apps/backend/procurement/services.py`, `apps/backend/aggregation/services.py`, `docs/development/PHASE3-DESIGN.md`, `docs/architecture/UNRESOLVED-QUESTIONS.md` (Q4 storage, Q8 deployment, Q9 inventory valuation are likely next-relevant).

## 10. Immediate next actions for the reviewer/continuator
1. Review PR #5 diff against `main` (should contain only Phase 3 backend/frontend/docs).
2. Confirm GitHub Actions (backend/frontend/compose-config) green on the final head; fix forward on the branch if needed.
3. Merge only after independent review; then sync local `main` and delete the merged branch (auto-delete is enabled).

## 11. PR #5 review remediation record (2026-12-15)

- Branch `feat/phase3-procurement-aggregation`, base `85b0cda`. Remediation commits: `363ca38` fix(backend): recompute requirement status and serialise fulfilment writes; `fd84cc6` test(backend): add Phase 3 review remediation regression tests; followed by a docs commit updating this handoff, the Phase 3 report, `PROJECT_STATUS.md` and `IMPLEMENTATION_LOG.md`.
- Finding 1 (status recomputation): `procurement/services.py::_recompute_requirement_status` now returns fulfilled/partially_fulfilled requirements to `open` when no received quantity remains. Draft/cancelled/expired are preserved; derived states remain non-manual.
- Finding 2 (concurrency): `procurement/services.py::_lock_requirement()` uses `select_for_update()` on the parent requirement row inside `tenant_context`. Applied (same lock order) in `create_delivery`, `update_delivery` (parent resolved, locked, then delivery re-fetched with `select_for_update()`), `transition_requirement` and `add_requirement_line`. Totals are computed and validated after locking, in the same transaction as the write.
- Finding 3 (batch integrity): `aggregation/services.py::update_batch` rejects actual `commodity_id`/`unit_id` changes when any `CollectionRecord` or procurement `DeliveryRecord` references the batch (organisation-scoped). Same-value resubmission is a no-op; metadata updates unaffected.
- New tests: `tests/integration/test_phase3_review_remediation.py` (5 tests) and `test_concurrent_deliveries_cannot_overfulfil` appended last in `tests/security/test_phase3_rls.py` (`django_db(transaction=True)`, two threads/independent connections, barrier-synchronised, exactly one of two 60-unit deliveries against a 100-unit line succeeds). See the test docstring and report section 7 for the catalogue-reseed test-environment note (Phase 2 transaction flush removes the seed; setup re-inserts minimal catalogue rows as test-DB owner and immediately re-enables/forces catalogue RLS; tenant tables untouched).
- Verification actually executed (2026-12-15, supersedes section 6 counts): Ruff pass; Django check 0 issues; `makemigrations --check` clean; SQLite pytest **41 passed, 15 skipped in 72.62s**; owner migrations OK; PostgreSQL pytest as `agriflow_app` with `RUN_RLS_TESTS=1` **56 passed in 131.74s** (includes the concurrency test in full-suite order); frontend ESLint/TypeScript pass, Vitest **31 passed**, production build pass; `docker compose config -q` pass; `agriflow-db-1`/`agriflow-redis-1` healthy.
- PR #5 remains open and unmerged. Confirm GitHub Actions on the remediation head with `gh pr checks 5` before review/merge. Do not start Phase 4 until PR #5 is independently reviewed and merged.

## 12. Final batch-integrity concurrency remediation (2026-12-15)

- Starting head `6d0e9eb` on `feat/phase3-procurement-aggregation`; PR #5 left OPEN and UNMERGED; Phase 4 not started; no `main` changes.
- Gap: section 11 Finding 3 was sequential only — `update_batch()` checked references/changed commodity/unit without a batch lock, `create_collection()` created references without a batch lock, and procurement delivery create/update validated the batch commodity/unit from an unlocked read.
- Fix (code in `aggregation/services.py` `_lock_batch` and `procurement/services.py` `_lock_batch`/`_lock_batches`): all batch-reference-creating/changing paths take the organisation-scoped batch row `select_for_update()` inside `tenant_context`, re-fetch and validate current commodity/unit after locking. Global lock order: **requirement row → batch row(s) sorted by `str(pk)` → delivery row**; aggregation paths take only the batch lock, so no cycle. `transition_batch()` also uses `_lock_batch()`. No migrations/API/dependency/frontend changes.
- New tests `tests/security/test_phase3_batch_concurrency.py` (PostgreSQL-only, `transaction=True`, independent threads/connections, holder-lock + blocked-contender design): batch mutation vs collection creation; collection-first blocks batch mutation; batch mutation vs delivery creation.
- Verification actually executed (2026-12-15): Ruff pass; Django check 0 issues; `makemigrations --check` clean; SQLite pytest **41 passed, 18 skipped**; PostgreSQL targeted **7 passed**; PostgreSQL full suite as `agriflow_app`, `RUN_RLS_TESTS=1`: **59 passed**; frontend ESLint/TypeScript/Vitest **31 passed**/production build pass; `docker compose config -q` from repo root pass (exit 0); unrelated containers and ports 3001/8001 untouched; browser click-through NOT performed. CI to confirm on PR #5 after push — do not claim from local results.
- Next step: independent review of PR #5 and CI on the new head. Do not merge or start Phase 4 from this handoff alone.

## 13. Deterministic lock-wait evidence + local service recovery (2026-12-15)

- Starting HEAD `86cb861f6f5e9e89bd667c749e25c0a8651291c9`, branch `feat/phase3-procurement-aggregation`, PR #5 open/unmerged. This section was added instead of rewriting section 12 history.
- Startup error root cause: frontend preview on 3001 returned 500 on all routes with log `Cannot find module './956.js'` — the `next start` process (started 20:14) held stale in-memory manifests after `.next` was overwritten by a later verification build (21:14/21:53). Backend 8001 health was already 200. Fix: stop only the AgriFlow frontend preview, clean production build, restart on 3001 (→200 for `/` and `/login`); restart backend preview on 8001 with existing local PG env as `agriflow_app` (→health 200). PG/Redis containers were healthy and NOT recreated. No `.env` file locally (only `.env.example`); existing Compose-default credentials reused unchanged — no values recorded anywhere, no missing variables, nothing invented/rotated. Confirmed live: `current_user=agriflow_app`, db `agriflow`, `agriflow_app.rolbypassrls=false`; migrations current (`migrate --check` clean). Ports 3000/8000/5432 untouched.
- Test harness improvement (tests only, no production change): replaced 750 ms sleep + thread-alive check with real PostgreSQL evidence — each thread records `pg_backend_pid()`; monitoring uses `pg_blocking_pids(contender)` as the primary proof and checks whether it contains the holder pid. If it does not, `pg_locks` tuple-lock inspection is used as a fallback diagnostic. A bounded 15 s deadline fails explicitly; holder released only after observed wait. Works as `agriflow_app` (test passes in seconds; permission failure would loop to explicit deadline failure).
- Both orderings, all via actual services where the holder creates the reference: mutation-first vs collection, collection-first (real `create_collection()` in outer tenant txn, nested savepoints) blocks mutation, mutation-first vs delivery, delivery-first (real `create_delivery()` in outer tenant txn) blocks mutation. 4 tests in `tests/security/test_phase3_batch_concurrency.py`.
- Verification actually executed (2026-12-15): Ruff pass; Django check 0; migration check clean; SQLite 41 passed/19 skipped in 50.05s; PostgreSQL targeted concurrency `RUN_RLS_TESTS=1` as `agriflow_app` 4 passed in 9.79s; PostgreSQL full suite 60 passed in 95.52s; frontend ESLint/TypeScript pass, Vitest 31 passed, production build pass; `docker compose config -q` exit 0; backend health 200; frontend 3001 → 200. Browser visual QA NOT performed.
- Operational note: do NOT run `next build` while the 3001 `next start` preview is serving from the same `.next` — that recreates the stale-manifest 500. Stop preview → build → restart preview.
- Next step: independent review/CI on PR #5 new head. Do not merge, do not start Phase 4.
## 14. Phase 3 merge closeout and browser smoke QA (2026-12-15)

- PR #5 merged into `main` by regular merge commit `2ef7b846e013789361993dd2a3be6f6b8f76164a` at 2026-12-15 20:47:45Z. Reviewed head: `54222b7c90225457aa4b1cc8c41c087dcfebf791`. Final CI run 49642502821: backend, frontend and compose-config all SUCCESS; preceding run 49642489102 on the same head also all SUCCESS.
- Local `main` is synced with `origin/main`, clean, HEAD `2ef7b846e013789361993dd2a3be6f6b8f76164a`. Remote Phase 3 feature branch auto-deleted. Local preview frontend 3001 and backend 8001 both HTTP 200; PG/Redis healthy and unrelated services untouched.
- Chrome visual smoke: landing, login, registration and forgot-password pages desktop; login true mobile viewport 390×844. Responsive widths 320/360/390/768/1024/1440 had no horizontal overflow. Sign-in and registration inputs all had associated labels; password visibility buttons had accessible names; page had main landmark and h1.
- `/app/procurement` and `/app/aggregation` redirected unauthenticated visitors to login as designed. No authenticated click-through was done; no disposable QA user or organisation was created. This is not full browser E2E or complete WCAG audit.
- **Next gate before Phase 4 BUILD:** perform authenticated browser QA of procurement and aggregation list/detail pages, create/update/transition flows, validation/error handling, responsive layout and keyboard/focus behaviour using a disposable local QA organisation, then remove its test data. Do not rerun Phase 3 implementation or reopen its domain design without a concrete defect.
