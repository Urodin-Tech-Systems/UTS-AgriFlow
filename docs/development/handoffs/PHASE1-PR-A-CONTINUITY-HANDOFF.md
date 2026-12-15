# Phase 1 PR-A — Continuity Handoff (Internal Engineering Record)

| Field | Value |
|---|---|
| Document type | Internal engineering continuity handoff |
| Public counterpart | `docs/development/PHASE1-PR-A-IMPLEMENTATION-REPORT.md` |
| Repository (local) | `C:\Users\fortu\UTS\Projects\UTS-AgriFlow` |
| GitHub repository | `https://github.com/Urodin-Tech-Systems/UTS-AgriFlow` (public visibility; proprietary licence terms in `docs/legal/PROPRIETARY-NOTICE.md`) |
| Phase 0 reference | Merged via PR #1; merge commit `990e21a` on `main` |
| PR-A branch | `feat/phase1-identity-tenancy-backend` |
| PR-A base commit | `990e21a` (`main`) |
| PR-A implementation HEAD | `cea977c` |
| Working-tree status | Clean at `cea977c` prior to the documentation-quality revision; the revision itself is a subsequent documentation-only commit (tip obtainable via `git log -1`) |
| Push / PR / CI status | Not pushed. No pull request opened. GitHub Actions has not run for this branch. `main` unmodified. |

## 1. Repository state summary

- `main` == `990e21a`.
- `feat/phase1-identity-tenancy-backend` == `cea977c` plus a documentation-only revision commit.
- Phase 0 and PR-A planning are complete and must not be repeated. Remaining sequence: push/PR/CI for PR-A, then Phase 1 PR-B (frontend foundation).

## 2. Implemented backend capabilities (PR-A)

| Area | Capability | Location |
|---|---|---|
| Identity | Custom UUID user, email `USERNAME_FIELD`, lower-case normalization; registration, login/logout, profile GET/PATCH, CSRF endpoint | `apps/backend/identity/` |
| Account security | Hashed single-use tokens (verify 24h, reset 1h, invitation 72h); enumeration-safe reset; Django password validators; per-IP+email throttling (locmem) | `apps/backend/identity/{models,services,throttling,views}.py`, `apps/backend/core/tokens.py` |
| Account policy | Unverified users may log in; organisation creation requires verified email; invitation acceptance requires matching normalized email | `identity/services.py`, `organizations/services.py` |
| Organisations | Create (creator = Owner, system roles seeded), retrieve, update, lifecycle active/suspended/closed | `apps/backend/organizations/{models,services,views}.py` |
| Memberships & invitations | Member list/status transitions; hashed invitations; email-matched acceptance; Owner role not grantable by invitation | `apps/backend/organizations/` |
| RBAC | 8 permissions; 10 system roles; custom roles; subset-of-actor escalation check; last-active-owner protection; deny-by-default | `apps/backend/organizations/{permissions,services}.py` |
| Caller context | `me/organisations`, `me/switch-organisation` (session `active_org_id` after server-side verification) | `apps/backend/organizations/{services,views}.py` |
| Tenant context | Transaction-local `set_config(..., true)`; `tenant_context` / `user_context`; no-op off PostgreSQL | `apps/backend/core/tenancy.py`, `apps/backend/core/middleware.py` |
| RLS | ENABLE + FORCE on 7 tables; `tenant_isolation` USING/WITH CHECK policies; migrations as owner | `organizations/migrations/0001`, `core/migrations/0002` |
| Database roles | `agriflow_owner` (LOGIN, NOBYPASSRLS, no CREATEDB, DDL) / `agriflow_app` (LOGIN, NOBYPASSRLS, non-superuser, runtime; local CREATEDB for tests only) | `infrastructure/docker/postgres/init-roles.sh`, `docker-compose.yml` |
| Audit | Append-only `AuditEvent`; model guard; `REVOKE UPDATE, DELETE` for `agriflow_app`; no secrets/tokens in metadata | `apps/backend/core/{models,audit}.py` |
| API docs | `/api/v1/` versioning; OpenAPI at `/api/v1/schema/`, Swagger UI at `/api/v1/docs/`; `@extend_schema` on all views | `apps/backend/config/urls.py`, `identity/views.py`, `organizations/views.py`, `core/views.py` |
| CI | Owner runs checks + migrations; `agriflow_app` runs pytest with `RUN_RLS_TESTS=1` on PostgreSQL | `.github/workflows/ci.yml` |

## 3. Verification record (executed 2026-12-15)

Environment: Python 3.13 venv at `apps/backend/.venv`; Docker Engine 29.10.1; Compose v5.8.1; PostgreSQL 16-alpine; Redis 7-alpine.

| # | Command / check | Result |
|---|---|---|
| 1 | `ruff check .` (from `apps/backend`) | Pass |
| 2 | `python manage.py check` | 0 issues |
| 3 | `python manage.py makemigrations --check --dry-run` | No changes detected |
| 4 | `python manage.py spectacular --file <tmp>` | Exit 0; 0 errors; schema 28,428 bytes |
| 5 | `python manage.py migrate` as `agriflow_owner` (`POSTGRES_PORT=5440`) | All migrations OK, incl. RLS RunPython |
| 6 | `pg_class` inspection | `relrowsecurity=t`, `relforcerowsecurity=t` on all 7 tenant tables; `tenant_isolation` policy present on each |
| 7 | `RUN_RLS_TESTS=1 python -m pytest -q` as `agriflow_app` on PostgreSQL | **27 passed in 49.37s** |
| 8 | `python -m pytest -q` on SQLite fallback | **20 passed, 7 skipped in 32.45s** |
| 9 | Secret-pattern scan of `git diff 990e21a..HEAD` | No matches |
| 10 | Frontend checks | Not re-run locally (frontend untouched by PR-A); unchanged CI job governs |

Route to reproduce #7: start Compose PostgreSQL with `POSTGRES_HOST_PORT=5440`, migrate as `agriflow_owner`, then run pytest with `POSTGRES_USER=agriflow_app` and `RUN_RLS_TESTS=1`. Passwords: local placeholders only, sourced from `.env`/`.env.example` (values intentionally not recorded in this document).

## 4. Local environment status

| Item | State |
|---|---|
| Docker Engine / Compose | 29.10.1 / v5.8.1, operational. CLI path may not be on PATH in every shell: `%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe` |
| PostgreSQL (AgriFlow Compose) | `postgres:16-alpine`, healthy, host port **5440** (`POSTGRES_HOST_PORT=5440`), container `agriflow-db-1` |
| Redis (AgriFlow Compose) | `redis:7-alpine`, healthy, port 6379, container `agriflow-redis-1` |
| Host port 5432 | Occupied by unrelated container `uts-website-db-1`. Constraint: never stop, remove, or alter that container for AgriFlow work |
| Backend venv | `apps/backend/.venv` (Python 3.13); `.venv\Scripts\python.exe` |

## 5. Binding approved decisions (do not reopen without a concrete technical blocker)

1. Django-managed global identity; UUID primary key; email `USERNAME_FIELD`; OIDC-ready schema only (OIDC/JWT deferred).
2. Session authentication; HttpOnly cookies; CSRF protection.
3. One global identity may belong to multiple organisations; authentication and membership remain separate.
4. Organisation-scoped RBAC; deny by default; server-side enforcement on every organisation-scoped request.
5. Application authorization **plus** PostgreSQL RLS; transaction-local `set_config(..., true)`; missing tenant context denies access.
6. Separate roles: `agriflow_owner` (DDL/migrations) and `agriflow_app` (runtime, `NOBYPASSRLS`, no DDL).
7. Append-only audit events; no secrets, raw tokens, or passwords in audit metadata or logs.
8. URL API versioning at `/api/v1/`; OpenAPI maintained; new versions only for genuine breaking changes.
9. Modular monolith; no microservices without an approved ADR.
10. Proprietary commercial IP; no open-source licence; repository visibility remains public; component-level open-sourcing only via separate explicit approval.
11. Pilot segment: commodity traders and aggregators.
12. PR-B owns the frontend design tokens, auth screens, and same-origin API proxy. Backend-only changes in PR-B require a separately scoped task.

## 6. Outstanding limitations and deferred work

| # | Item | Location / reference |
|---|---|---|
| L1 | Branch not pushed; no PR; CI not yet executed on GitHub | §7 below |
| L2 | Email delivery: console backend (dev) / locmem (tests); production provider unwired | `identity/services.py`, settings `EMAIL_BACKEND` |
| L3 | Auth throttling: locmem cache (single process); Redis-backed cache required for production | `identity/throttling.py` |
| L4 | No Celery workers/tasks; tenant-context helper exists but worker isolation is unimplemented/untested | `core/tenancy.py` |
| L5 | `agriflow_app` CREATEDB present locally for pytest; remove in production | `init-roles.sh`, `.env.example` |
| L6 | OpenAPI response bodies generic for service dict responses; request schemas exact | `identity/views.py`, `organizations/views.py` |
| L7 | Test-DB topology: pytest-django migrates as connecting user; CI owner-migration step covers the production DDL path | `.github/workflows/ci.yml`, implementation report §10.5 |
| L8 | Open questions Q4–Q10, Q12–Q14 (storage, payments, pricing, pilot evidence, legal, deployment/backup, valuation, offline sync, search) | `docs/architecture/UNRESOLVED-QUESTIONS.md` |
| L9 | Frontend foundation not implemented | §8 below (PR-B) |

## 7. PR-A delivery status and next administrative step

| Step | State |
|---|---|
| Local implementation + commits | Complete (`6a35f9f` … `cea977c`) |
| Push to origin | Pending |
| Pull request | Not opened |
| GitHub Actions | Not run for this branch; result must not be claimed until observed |
| Merge | Not performed; `main` unmodified |

Next administrative step: push `feat/phase1-identity-tenancy-backend`, open the pull request against `main`, and confirm all Actions jobs pass (backend owner-migrate + `agriflow_app` RLS suite, frontend lint/typecheck/test/build, compose-config).

## 8. Next task — Phase 1 PR-B: frontend foundation

| Field | Specification |
|---|---|
| Suggested branch | `feat/phase1-frontend-foundation` (created from updated `main` after PR-A merges, or from the PR-A branch tip if sequenced locally) |
| Constraints | Local commits only unless otherwise instructed; no push/merge without instruction; no backend feature expansion; no business modules |
| Local database | PostgreSQL host port 5440 (`POSTGRES_HOST_PORT=5440`); port 5432 constraint in §4 applies unchanged |

### 8.1 PR-B scope

1. Design system from ADR-0011 and approved tokens: primary forest `#174B35`, field green `#287A50`, harvest gold `#D9A52E`, maize `#F1D78A`, background `#F5F7F2`, surface `#FFFFFF`, text `#202B24`, muted `#738075`, plus semantic success/warning/danger/info colours at accessible contrast. Tailwind theme tokens and CSS variables; consistent typography, spacing, radii, borders, shadows; reusable Button, Input/Field (accessible labels and errors), Card, Table, Dialog, navigation components. No per-feature colour schemes; no heavy gradients or decorative effects.
2. Same-origin API access: browser calls to `/api/v1/*` use Django session cookies; CSRF token obtained from `GET /api/v1/auth/csrf` and sent as `X-CSRFToken` on mutations; development proxy via Next.js rewrites to the API. No tokens in web storage. Dev topology documented in `docs/development/LOCAL-SETUP.md`.
3. Authentication screens wired to PR-A endpoints: register, login, logout, email verification, resend verification, password-reset request and confirmation, change password, profile (`me` GET/PATCH). Unverified-email policy surfaced in UI (sign-in allowed; verified notice; organisation creation gated by API 403). Enumeration-safe reset copy.
4. Organisation flows: `me/organisations` list, organisation switcher (`me/switch-organisation`), create organisation, invitation acceptance (email-match rule; rejection may present as 400 under PostgreSQL RLS or 403 under the SQLite fallback — handle both).
5. Workspace shell: responsive navigation (desktop sidebar, mobile navigation) with verified organisation context; organisation entries rendered only for verified active membership; member list and role display; permission catalogue from `GET /permissions`. UI permission logic is cosmetic; the backend remains the security boundary.
6. Tests and quality gates: unit/component tests where the existing Vitest setup supports them; `npm run lint`, `typecheck`, `test`, `build` green; manual auth-flow verification against the local stack with results recorded exactly.
7. Documentation: `PROJECT_STATUS.md`, `IMPLEMENTATION_LOG.md`, frontend setup notes, reference to `/api/v1/docs/`.

### 8.2 PR-B exclusions

Marketplace, procurement, inventory, warehousing, logistics, subscriptions/billing, payments, offline synchronization, OIDC/JWT implementation, new backend features, and design-token changes beyond §8.1.1. Backend gaps discovered during PR-B are recorded as follow-up tasks, not implemented silently.

### 8.3 PR-B acceptance criteria

- Design tokens defined once (Tailwind theme/CSS variables) and consumed by all PR-B components; no feature-local colour schemes.
- Register → verify → login → create/switch organisation → invite acceptance flows function against the local backend via the same-origin proxy with CSRF enforced.
- Unauthenticated and non-member states render deny-by-default screens; no organisation data renders without verified membership context from the API.
- Responsive desktop and mobile navigation verified.
- Lint, typecheck, tests, and production build pass; exact results recorded in a PR-B implementation report at `docs/development/PHASE1-PR-B-IMPLEMENTATION-REPORT.md` (public-facing standard per ADR/report conventions), with an updated continuity handoff if the session boundary requires one.
- `main` unmodified by direct commits; delivery on the PR-B feature branch only.

## 9. Priority inspection list for the next engineering session

| Priority | Path | Purpose |
|---|---|---|
| 1 | `AGENTS.md` | Binding engineering rules and working protocol |
| 2 | `docs/development/PHASE1-PR-A-IMPLEMENTATION-REPORT.md` | Public implementation record and evidence |
| 3 | `docs/development/handoffs/PHASE1-PR-A-CONTINUITY-HANDOFF.md` (this file) | Repository state and PR-B specification |
| 4 | `docs/architecture/AGF-ARCH-001_UTS-AgriFlow_Master_Product_Strategy_and_Architecture.md` | Approved architecture baseline (relevant sections) |
| 5 | `docs/adr/0003-identity-and-organisations.md`, `0004-multi-tenancy-postgres-rls.md`, `0005-authentication-and-authorization.md`, `0006-api-versioning-and-openapi.md`, `0011-proprietary-ip-and-design-identity.md` | Accepted decisions, incl. design identity |
| 6 | `docs/architecture/UNRESOLVED-QUESTIONS.md` | Closed/open decision register |
| 7 | `apps/backend/core/tenancy.py`, `core/middleware.py`, `core/audit.py` | Tenant-context contract and audit behaviour |
| 8 | `apps/backend/identity/{models,services,views,urls}.py` | Identity API surface for frontend wiring |
| 9 | `apps/backend/organizations/{services,views,urls,permissions}.py` | Organisation/RBAC API surface for frontend wiring |
| 10 | `apps/backend/tests/security/test_rls.py` | RLS guarantees and PostgreSQL test topology |
| 11 | `docker-compose.yml`, `.env.example`, `infrastructure/docker/postgres/init-roles.sh`, `docs/development/LOCAL-SETUP.md` | Local environment, roles, ports |
| 12 | `.github/workflows/ci.yml` | CI topology (owner migrate, app-role tests) |
| 13 | `PROJECT_STATUS.md`, `IMPLEMENTATION_LOG.md` | Status record and evidence log |
| 14 | `docs/legal/PROPRIETARY-NOTICE.md`, `docs/legal/THIRD-PARTY-LICENCES.md` | IP/licence constraints |
