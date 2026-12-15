# UTS AgriFlow — Phase 1 PR-A Agent Report (Backend Foundation)

**Branch:** `feat/phase1-identity-tenancy-backend` (base: `main` @ `990e21a`, Phase 0 merge PR #1)
**Date:** 2026-12-15
**Author role:** Primary development agent (Phase 1 PR-A implementation task)
**Status:** Implemented and verified locally. **Not pushed, not merged** — per instructions. `main` untouched.

> How to use this report: §1–§10 are the PR-A completion evidence. §11 is the exact, copy-ready instruction set for the next task (PR-B frontend). §12 lists honest limitations. If you only read two sections, read §5 (test evidence) and §11 (next instructions).

---

## 1. Implemented functionality

### 1.1 Identity (`apps/backend/identity/`)
- Custom `User` model: UUID primary key, email as `USERNAME_FIELD`, full-email lower-case normalisation, `is_verified` derived from `email_verified_at`, OIDC-ready placeholder fields (`external_idp`/`external_subject` with uniqueness constraint; no OIDC/JWT implemented — deferred by design).
- Registration, login (Django session, HttpOnly cookie), logout, current-user profile (GET/PATCH `/auth/me`), CSRF endpoint (`/auth/csrf`).
- Email verification and password reset with **hashed, single-use, expiring tokens** (SHA-256 hashes stored only; verify TTL 24h, reset TTL 1h). Password-reset request is enumeration-safe (identical 200 response whether or not the account exists). Change-password requires current password. Django password validators enforced on register/reset/change.
- Development email via console backend (locmem in tests); reset/verify tokens are never returned in API responses or written to audit/logs.
- **Unverified-email policy (documented):** unverified users may log in and use profile, but **organisation creation requires a verified email**; invitation acceptance requires the account email to match the invitation email.
- Lightweight per-IP+email throttling on auth endpoints (locmem cache in dev — see limitations).

### 1.2 Organisations & authorisation (`apps/backend/organizations/`)
- Organisation creation (creator becomes **Owner**; system roles/permissions seeded transactionally), retrieval, update, lifecycle transitions (active ↔ suspended → closed; closed is terminal).
- Memberships with statuses (active/suspended/removed); member listing.
- Invitations: hashed single-use tokens, 72h TTL, email-matched acceptance; the Owner role cannot be granted by invitation; inviting with a specific role requires `member.assign_role` and cannot exceed the inviter's own permissions.
- RBAC: 8-permission catalogue (`org.update`, `org.suspend`, `member.list`, `member.invite`, `member.revoke`, `member.assign_role`, `role.manage`, `audit.view`); system roles Owner (all), Administrator (all but suspend), Manager, Procurement/Field/Warehouse/Finance/Logistics/Analyst officers, General Member (`member.list` only). Custom role create/update/delete (system roles immutable); role assign/remove with **subset-of-actor-permissions escalation check**.
- **Last active owner protection:** the sole remaining active owner cannot be revoked, suspended, or demoted.
- Current-user organisation listing and organisation switching (sets `active_org_id` in session after server-side membership verification). Client-supplied organisation IDs are never trusted without a verified active membership + permission check.
- Deny-by-default: authentication alone grants no organisation access.

### 1.3 Tenancy, RLS & audit (`apps/backend/core/`)
- `tenant_context(org_id, user_id, user_email)` / `user_context(user_id, user_email)`: transaction-local `set_config(..., true)`; reusable helper for future background jobs (no workers exist yet — not claimed as configured).
- Append-only `AuditEvent` with model-level guard; security-sensitive actions recorded (auth login/logout events, organisation create/update/status/switch, invitations, member revoke/suspend/reactivate, role create/update/delete/assign/remove, invitation acceptance) **without passwords, raw tokens, or secrets** in metadata.

## 2. Architecture decisions & files changed

Approved decisions implemented as-is (not reopened): Django-managed identity + session auth + CSRF (HttpOnly cookies), OIDC-ready boundary only, `/api/v1/` URL versioning + OpenAPI, PostgreSQL RLS with owner/app role split, proprietary IP (no OSS licence), repo remains PUBLIC.

| Area | Files |
|---|---|
| Docs/ADR/legal | `docs/adr/0003,0004,0005,0006` (Accepted), `docs/adr/0011-proprietary-ip-and-design-identity.md` (new), `docs/legal/PROPRIETARY-NOTICE.md`, `docs/legal/THIRD-PARTY-LICENCES.md`, `docs/architecture/UNRESOLVED-QUESTIONS.md` (Q1/Q2/Q3/Q11 closed), `docs/development/LOCAL-SETUP.md` |
| Identity | `apps/backend/identity/{models,serializers,services,throttling,views,urls,apps}.py`, `identity/migrations/0001` |
| Organisations | `apps/backend/organizations/{models,permissions,serializers,services,views,urls,apps}.py`, `organizations/migrations/0001` (incl. RLS RunPython) |
| Core tenancy/audit | `apps/backend/core/{tenancy,tokens,audit,middleware,models,views}.py`, `core/migrations/0001,0002` (incl. RLS + audit privilege revoke) |
| Wiring | `apps/backend/config/settings.py`, `config/urls.py`, `apps/backend/pyproject.toml` (Ruff per-file ignore for generated migrations) |
| Infra/CI | `docker-compose.yml`, `.env.example`, `infrastructure/docker/postgres/init-roles.sh`, `.github/workflows/ci.yml` |
| Tests | `tests/conftest.py`, `tests/unit/test_identity_models.py`, `tests/integration/test_auth_flow.py`, `tests/integration/test_organizations.py`, `tests/security/test_rls.py` |
| Status | `PROJECT_STATUS.md`, `IMPLEMENTATION_LOG.md` |

Notable implementation finding (fixed during verification): invitation acceptance originally used `select_related("organisation")` under user-context; on PostgreSQL the not-yet-member invitee cannot see the organisation row under RLS, so the join dropped the invitation. Fixed by fetching IDs under user-context and re-fetching inside tenant context (comment in `organizations/services.py`).

## 3. Database roles & RLS implementation

- Bootstrap superuser only provisions roles (`infrastructure/docker/postgres/init-roles.sh`): `agriflow_owner` (LOGIN, NOBYPASSRLS, no CREATEDB — migrations/DDL) and `agriflow_app` (LOGIN, NOBYPASSRLS, no superuser — runtime). `agriflow_app` currently has CREATEDB **for local test-database creation only** (documented in the script and `.env.example` as must-remove in production).
- Migrations run as owner create tables + policies; default privileges grant `agriflow_app` table/sequence DML; migrations additionally grant explicitly (only if the role exists) and **REVOKE UPDATE, DELETE on `core_auditevent` from `agriflow_app`** (audit is INSERT/SELECT only at runtime).
- All 7 tenant tables have **ENABLE + FORCE ROW LEVEL SECURITY** with a `tenant_isolation` policy (USING + WITH CHECK), verified directly in `pg_class` after migration (all `relrowsecurity=t`, `relforcerowsecurity=t`).
- Tenant context: `set_config('app.current_org'|'app.current_user'|'app.current_email', ..., true)` — transaction-local, so pooled connections cannot leak context (proven by test). Missing/empty context → policies evaluate to NULL → **zero tenant rows visible and writes rejected**. Organisation table policy also allows rows the current user is a member of (needed for membership resolution); membership policy allows own rows or current-org rows (enables `user_context` lookups); invitation policy allows current-org or email-matched rows.
- Runtime role genuinely subject to RLS: RLS tests assert `current_user = agriflow_app`, `rolbypassrls = false`, `rolsuper = false`, and fail otherwise (never run as superuser/owner).
- SQLite remains a dev fallback only: `_set_local` is a no-op off PostgreSQL; `RUN_RLS_TESTS=1` on a non-PostgreSQL backend **fails** the RLS tests instead of silently passing.

## 4. API endpoint inventory (all under `/api/v1/`)

Health/schema: `GET /health/` (also `/api/v1/health/`), `GET /api/v1/schema/` (OpenAPI JSON/YAML), `GET /api/v1/docs/` (Swagger UI).

Identity (`/api/v1/auth/...`, all session-cookie auth unless noted):
`GET csrf` (AllowAny) · `POST register` (AllowAny) · `POST login` (AllowAny) · `POST logout` · `GET|PATCH me` · `POST verify-email` (AllowAny) · `POST resend-verification` · `POST password-reset` (AllowAny, enumeration-safe) · `POST password-reset/confirm` (AllowAny) · `POST change-password`

Organisations (all authenticated; membership + permission verified server-side per operation):
`GET permissions` (catalogue) · `POST organisations` · `GET|PATCH organisations/{id}` · `POST organisations/{id}/suspend|reactivate|close` · `GET organisations/{id}/members` · `POST organisations/{id}/members/{mid}/revoke|suspend|reactivate` · `POST organisations/{id}/members/{mid}/roles` · `DELETE organisations/{id}/members/{mid}/roles/{role_id}` · `POST organisations/{id}/invitations` · `POST invitations/accept` · `GET|POST organisations/{id}/roles` · `PATCH|DELETE organisations/{id}/roles/{role_id}` · `GET organisations/{id}/audit` · `GET me/organisations` · `POST me/switch-organisation`

## 5. Tests executed and exact results (evidence)

All runs 2026-12-15 on this machine (Python 3.13 venv `apps/backend/.venv`; Docker Engine 29.10.1, Compose v5.8.1; PostgreSQL 16-alpine via project Compose on host port **5440** because unrelated `uts-website-db-1` holds 5432 — untouched; Redis 7 healthy):

| Gate | Result |
|---|---|
| `ruff check .` | **pass** (after `ruff format`; generated migrations excluded from E501/I001 via per-file-ignores) |
| `manage.py check` | **0 issues** |
| `makemigrations --check --dry-run` | **No changes detected** |
| `manage.py spectacular` | **exit 0, 0 errors**, schema 28,428 bytes (`@extend_schema` on all function views; request schemas precise, response bodies generic objects — see §12) |
| `migrate` as `agriflow_owner` (PG16) | **all migrations OK**, incl. RLS RunPython; `pg_class` confirms ENABLE+FORCE on 7 tables |
| Backend pytest on **PostgreSQL as `agriflow_app`**, `RUN_RLS_TESTS=1` | **27 passed in 49.37s** (20 unit/integration + 7 RLS security tests) |
| Backend pytest on SQLite fallback | **20 passed, 7 skipped in 32.45s** (RLS tests skip without PostgreSQL) |
| Docker | `agriflow-db-1` healthy on 5440, `agriflow-redis-1` healthy; `uts-website-db-1` never stopped/removed/altered |

Coverage highlights: auth register/login/logout/profile, verify-token reuse rejection, reset enumeration-safety + reuse rejection, weak-password rejection, change-password; organisation multi-membership, unverified-cannot-create, non-member/guessed-UUID 403, invite→accept incl. wrong-email rejection and single-use, RBAC denials (General Member invite/update/role-list/self-promotion 403), Owner-role-by-invitation rejection, last-owner protection, org suspend/reactivate lifecycle, switching; RLS cross-tenant ORM+raw-SQL read isolation, cross-tenant INSERT rejection, UPDATE/DELETE affecting 0 rows, missing-context deny, own-memberships-only under user-context, connection-reuse no-leak A→none→B→none, audit UPDATE denied for runtime role.

Frontend was **not** changed by PR-A and its local checks were not re-run; the existing frontend CI job is unchanged and must pass on the PR. Nothing above is claimed beyond what was executed.

## 6. CI status

**Not pushed** (per PR-A instructions: do not push/merge), so no GitHub Actions run exists yet for this branch — this is stated plainly, not as a pass. CI was updated so that on push/PR it: provisions owner/app roles, runs `check` + `makemigrations --check` + `migrate` as `agriflow_owner`, then pytest as `agriflow_app` with `RUN_RLS_TESTS=1` against PostgreSQL; existing frontend and compose-config jobs preserved. **Next human action: push the branch, open the PR, and confirm Actions green before merging.**

## 7. Commit hashes

Local-only Conventional Commits on `feat/phase1-identity-tenancy-backend` (see `git log --oneline` on the branch). This report file is committed last, so its own commit is the branch tip at delivery time:

| Commit | Subject |
|---|---|
| `6a35f9f` | docs(adr): accept identity, tenancy and API decisions; record proprietary IP policy |
| `7cd5064` | feat(identity): add Django-managed identity with hashed expiring tokens |
| `eaa4c90` | feat(organizations): add organisations, memberships, invitations and org-scoped RBAC |
| `70e3d6f` | feat(tenancy): add transaction-local tenant context, Postgres RLS and append-only audit |
| `1e8c43f` | chore(infra): parameterise Postgres host port, provision DB roles, run CI tests as agriflow_app |
| `24dcafc` | docs: record Phase 1 PR-A backend status and verified evidence |
| *(this report commit)* | docs(phase1): add PR-A agent report with PR-B instructions — branch tip at delivery; obtain via `git log -1` |

Base before PR-A: `990e21a` (Phase 0 merge on `main`). No push, no merge, no PR created by this task.

## 8. Remaining limitations and blockers

1. **Not pushed:** branch/PR/Actions evidence pending owner push (deliberate per instructions).
2. **Email delivery:** dev console backend only; production transactional email (provider, templates, domain auth) not wired. Tokens never leave via API responses.
3. **Throttling:** locmem-cache based (single process). Must move to Redis-backed cache for multi-process production.
4. **No background workers yet:** `tenant_context` helper exists and is documented for jobs, but no Celery worker/task runs in PR-A; do not claim worker tenant isolation until workers exist and are tested.
5. **OpenAPI responses:** service-layer dict responses are documented as generic objects; request schemas are exact. Dedicated response serializers are a polish item (recommended in PR-B-adjacent backend cleanup, not a blocker).
6. **Test-DB nuance:** pytest-django creates/migrates the test DB as the connecting user (`agriflow_app`, hence local CREATEDB). FORCE RLS still subjects DML to policies, and CI separately migrates as owner to prove the production DDL path. Production must revoke CREATEDB from `agriflow_app`.
7. **Local port:** host 5432 is occupied by unrelated `uts-website-db-1`; use `POSTGRES_HOST_PORT=5440` locally (parameterised in Compose/.env.example). Never stop that container for AgriFlow work.
8. **Q4–Q10, Q12–Q14 still open** (storage provider, payments, pricing, pilot validation evidence, competitor research, Malawi legal review, deployment/backup, inventory valuation, offline sync protocol, search). Q9 legal review is release-blocking for production claims.

## 9. Confirmation that `main` was untouched

All PR-A work was done on `feat/phase1-identity-tenancy-backend` starting at `990e21a`. `main` was not modified, committed to, pushed to, or merged into. Nothing was pushed to any remote. Unrelated UTS projects and Docker workloads (including `uts-website-db-1`) were not modified. Repository visibility was not changed (remains PUBLIC). No open-source licence file was added.

## 10. Working tree cleanliness

Generated test logs (`pytest-*.log`, schema temp files) were removed before committing; `git status` was reviewed for secrets, `.venv`, `node_modules`, and SQLite files before staging. Dev-only password placeholders exist only where they already belong (`.env.example`, role-init defaults) — no real secrets, tokens, or credentials are in the diff.

## 11. Exact recommended next action — Phase 1 PR-B (frontend foundation)

Copy the block below as the next task instruction. PR-B must be built on its own feature branch (suggested: `feat/phase1-frontend-foundation`) after PR-A is pushed/reviewed; do not start business modules (marketplace/procurement/subscriptions) in PR-B.

```text
UTS AgriFlow — Phase 1 PR-B: Frontend Foundation (branch feat/phase1-frontend-foundation)

Context: PR-A backend is complete and verified locally (see PHASE1_PR_A_AGENT_REPORT.md).
Identity, organisations, memberships/invitations, RBAC, /api/v1/ APIs, PostgreSQL RLS and
audit are implemented; main and the PR-A branch must not be rewritten. Do not push/merge
unless instructed. Local PostgreSQL runs on host port 5440 (POSTGRES_HOST_PORT=5440;
5432 is held by unrelated uts-website-db-1 — never touch it).

Build ONLY the frontend foundation:
1. Design system from ADR-0011 / approved tokens: primary forest #174B35 (brand/nav),
   field green #287A50 (actions/active), harvest gold #D9A52E, maize #F1D78A,
   background #F5F7F2, surface #FFFFFF, text #202B24, muted #738075, plus semantic
   success/warning/danger/info colours with accessible contrast. Define Tailwind theme
   tokens + CSS variables; consistent typography, spacing, radii, borders, shadows;
   reusable Button/Input/Field (with accessible labels + error text), Card, Table,
   Dialog, Nav components. No per-feature colour schemes, no heavy gradients.
2. Same-origin API access (this PR owns it): configure the Next.js frontend so browser
   calls to /api/v1/* rely on Django session cookies (HttpOnly) with CSRF: fetch the
   csrftoken via GET /api/v1/auth/csrf, send X-CSRFToken on mutations, credentials:
   same-origin/include as appropriate for the chosen proxy (Next rewrites to the API
   in dev). Document the exact dev topology in LOCAL-SETUP.md. Never store tokens in
   localStorage; never treat frontend permission checks as security.
3. Auth screens wired to the real PR-A API: register, login, logout, email-verify
   (token from link), password-reset request + confirm, resend-verification,
   change-password, profile (me GET/PATCH). Handle the documented policy: unverified
   users can log in; show a "verify your email" notice; organisation creation requires
   verified email (surface the API 403 message). Enumeration-safe reset copy.
4. Organisation flows: my-organisations list, organisation switcher (POST
   me/switch-organisation; session active org), create-organisation (verified users),
   invitation acceptance page (token + email-match rules; note that wrong-email accepts
   are rejected — 400 on PostgreSQL RLS, 403 on SQLite fallback; handle both).
5. Workspace shell: responsive layout (desktop sidebar / mobile nav) for a signed-in
   individual with organisation context; org-scoped navigation entries only for
   verified active membership; member list + role display (read-only in PR-B except
   where endpoints already exist); permission catalogue display from GET /permissions.
   Deny-by-default in UI is cosmetic only — backend remains the boundary.
6. Tests/quality: component/unit tests for token usage and form validation where the
   existing Vitest setup allows; keep `npm run lint`, `typecheck`, `test`, `build`
   green; verify auth flows manually against the local stack (Compose db on 5440 +
   backend as agriflow_app for runtime) and record evidence honestly.
7. Docs: update PROJECT_STATUS.md / IMPLEMENTATION_LOG.md, add frontend setup notes,
   reference the OpenAPI docs at /api/v1/docs/. Conventional Commits, local only,
   no push/merge. Finish with a PR-B agent report mirroring PHASE1_PR_A_AGENT_REPORT.md
   structure, including exact commands run and their results.

Out of scope for PR-B: marketplace, procurement, inventory, subscriptions/billing,
payments, offline sync, OIDC/JWT, new backend features (file a follow-up backend task
if a frontend need exposes a backend gap; do not silently expand scope).
```

## 12. Handoff summary (30-second version for the owner)

- PR-A backend done + locally verified on PostgreSQL as the runtime role: **27/27 tests pass incl. RLS security tests**; SQLite fallback 20 pass / 7 RLS skipped; Ruff/check/migrations/OpenAPI clean.
- Branch `feat/phase1-identity-tenancy-backend` contains local commits only; **`main` untouched, nothing pushed**.
- Your next actions: (1) push the branch + open PR + confirm Actions green; (2) start PR-B from §11 above.
- Known debts to schedule: Redis-backed throttling + real email provider before production, remove `agriflow_app` CREATEDB in production, response serializers for OpenAPI polish, worker tenant-context tests when Celery workers land.
