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
