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
