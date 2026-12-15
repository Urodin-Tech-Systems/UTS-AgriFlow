# UTS AgriFlow — Phase 1 PR-A Implementation Report: Secure Identity and Organisation Foundation

**Product:** UTS AgriFlow (Urodin Tech Systems)
**Milestone:** Phase 1, PR-A — backend platform foundation
**Branch:** `feat/phase1-identity-tenancy-backend`
**Base commit:** `990e21a` (Phase 0 foundation merge, pull request #1)
**Implementation head commit:** `cea977c`
**Date:** 2026-12-15
**Status:** Implemented and verified against local PostgreSQL. The branch has not yet been pushed; GitHub Actions results are therefore pending (see §9).

---

## 1. Objectives and scope

Phase 1 establishes the secure identity and organisation foundation on which all subsequent AgriFlow modules depend. PR-A is limited to the backend platform foundation:

- Individual identity and session authentication.
- Organisation workspaces, memberships, invitations, and organisation-scoped role-based access control (RBAC).
- Multi-tenant data isolation using application authorization plus PostgreSQL Row-Level Security (RLS).
- Append-only audit logging of security-sensitive events.
- A versioned `/api/v1/` REST API with OpenAPI documentation.
- Reproducible local infrastructure: PostgreSQL 16, Redis 7, separated database roles, and CI configuration.

Explicitly out of scope for PR-A: frontend screens and design-system implementation (PR-B), marketplace, procurement, inventory, warehousing, logistics, subscriptions and billing, payments, offline synchronization, and OIDC/JWT federation. No business modules were implemented.

## 2. Identity and authentication

Identity is managed by Django as a global individual account, independent of any organisation membership.

- The custom user model uses a UUID primary key and requires email as the username (`USERNAME_FIELD`). Email addresses are normalized to lower case before storage and lookup, so accounts cannot be duplicated through case variation.
- Authentication uses server-side Django sessions with HttpOnly cookies and CSRF protection. A dedicated CSRF endpoint (`GET /api/v1/auth/csrf`) supports browser clients.
- Registration, login, logout, and profile endpoints (`/api/v1/auth/register`, `login`, `logout`, `me`) are implemented. Passwords are validated with Django's configured password validators.
- Email verification and password reset use **hashed, single-use, expiring tokens**. Only SHA-256 token hashes are stored; raw tokens are transmitted only by email and are never returned in API responses or written to audit records or logs. Verification tokens expire after 24 hours; password-reset tokens after 1 hour.
- Password-reset requests are enumeration-safe: the endpoint returns an identical response whether or not an account exists for the supplied address.
- Documented account policy: an unverified user may sign in and maintain a profile, but **organisation creation requires a verified email address**, and **invitation acceptance requires the account email to match the invitation email**. This ordering prevents unverified addresses from creating tenant workspaces while avoiding unnecessary sign-in friction.
- Authentication endpoints apply lightweight per-IP-and-email throttling. In the development environment this uses the local-memory cache; a Redis-backed cache is required before multi-process production deployment (see §10).
- The identity model contains reserved external-identity fields (`external_idp`, `external_subject`, with a uniqueness constraint) so that a future OIDC integration can link federated identities without restructuring the user model. No OIDC or JWT functionality is implemented in PR-A.

**Security implication:** authentication establishes *who* the user is; it grants no organisation access by itself. Every organisation-scoped operation additionally requires a verified active membership and, where applicable, a specific permission (see §3).

## 3. Organisations, memberships, and role-based access control

- **Organisations** support creation, retrieval, update, and a lifecycle of active, suspended, and closed states. Closed is terminal. The organisation creator becomes the organisation **Owner**, and the system role set is seeded transactionally with the organisation.
- **Memberships** are records linking a global user to an organisation, with active, suspended, and removed states. A single individual may hold memberships in multiple organisations, with independent roles in each.
- **Invitations** use hashed, single-use tokens with a 72-hour expiry, delivered by email. Acceptance is restricted to the invited email address. The Owner role cannot be granted through an invitation. Inviting a member with a specific non-default role requires the `member.assign_role` permission, and the granted role's permissions must be a subset of the inviter's permissions.
- **Permission catalogue** (organisation-scoped): `org.update`, `org.suspend`, `member.list`, `member.invite`, `member.revoke`, `member.assign_role`, `role.manage`, `audit.view`.
- **System roles:** Owner (all permissions), Administrator (all except `org.suspend`), Manager, Procurement Officer, Field Agent, Warehouse Officer, Finance Officer, Logistics Officer, Analyst, and General Member (`member.list` only). Custom roles can be created, updated, and deleted by users holding `role.manage`; system roles are immutable.
- **Privilege-escalation controls:** role assignment is rejected when the target role carries any permission the actor does not hold. Role listing, member administration, and organisation updates are denied to roles lacking the corresponding permission, regardless of client-side state.
- **Last-owner protection:** the sole remaining active Owner of an organisation cannot be revoked, suspended, or demoted, preventing accidental or malicious lock-out of a workspace.
- **Organisation selection:** `GET /api/v1/me/organisations` lists the caller's memberships; `POST /api/v1/me/switch-organisation` records the verified active organisation in the session. A client-supplied organisation identifier is never trusted: every organisation-scoped request re-verifies active membership and permission on the server.

## 4. Multi-tenant architecture and PostgreSQL Row-Level Security

Tenant isolation is enforced at two independent layers.

### 4.1 Application layer

Service-layer functions resolve the caller's membership first, verify organisation status and required permission, and only then open a tenant transaction. Tenant context is established with PostgreSQL transaction-local settings:

```sql
SELECT set_config('app.current_org',    :organisation_id, true),
       set_config('app.current_user',   :user_id,        true),
       set_config('app.current_email',  :user_email,     true);
```

The `true` flag makes each setting transaction-local: context disappears at transaction end, so pooled or reused connections cannot leak one tenant's context into another tenant's request. A `user_context` variant (user and email only, no organisation) is used solely to resolve the caller's own memberships and email-matched invitations before an organisation context exists. Both helpers are reusable by future background jobs, which must establish explicit tenant context per job; no background workers are configured in PR-A.

### 4.2 Database layer

- Two database roles are provisioned (`infrastructure/docker/postgres/init-roles.sh`):
  - `agriflow_owner` — LOGIN, `NOBYPASSRLS`, no `CREATEDB`. Used for migrations and DDL only.
  - `agriflow_app` — LOGIN, `NOBYPASSRLS`, not a superuser. Used at runtime. In local development it additionally holds `CREATEDB` so the test runner can create test databases; this must be removed in production.
- The following seven tenant-owned tables have **ROW LEVEL SECURITY enabled and forced** (`ENABLE` + `FORCE`), each with a `tenant_isolation` policy defining both row visibility (`USING`) and write admissibility (`WITH CHECK`):
  `organizations_organisation`, `organizations_membership`, `organizations_role`, `organizations_rolepermission`, `organizations_membershiprole`, `organizations_invitation`, and `core_auditevent`.
- Policies read the transaction-local settings through `NULLIF(current_setting(..., true), '')`, so **missing tenant context denies access**: tenant tables return no rows and writes are rejected.
- Cross-tenant effects are structurally prevented: inserting a row for another organisation violates the `WITH CHECK` clause, while updates and deletes against another tenant's rows affect zero rows because those rows are invisible under the `USING` clause.
- The organisation table policy additionally permits rows for organisations where the current user holds a membership; this is required for membership resolution and remains bounded by the caller's own membership records.
- `agriflow_app` is granted `SELECT, INSERT` only on `core_auditevent`, with `UPDATE` and `DELETE` explicitly revoked.
- SQLite remains available as a lightweight development fallback (tenant-context calls are no-ops off PostgreSQL). RLS behaviour is authoritative only on PostgreSQL; the RLS test module fails rather than passes when forced to run against a non-PostgreSQL backend.

**Security implication:** even if application authorization were bypassed or misused, the database itself refuses cross-tenant reads and writes for the runtime role. The runtime role cannot bypass RLS, is not the table owner subject to owner bypass, and holds no DDL rights.

Verification note: during development, one defect was found and corrected — invitation acceptance initially joined the organisation row while operating in user context; because a not-yet-member cannot see the organisation row under RLS, the join discarded the invitation on PostgreSQL. The lookup now retrieves identifiers in user context and re-fetches records inside tenant context. The corrected behaviour is covered by the PostgreSQL integration tests.

## 5. Audit logging

Security-sensitive actions are recorded in an append-only `AuditEvent` table: authentication events, organisation creation, update, status transitions and switching, member invitation, acceptance, suspension, reactivation and revocation, and role creation, update, deletion, assignment and removal. Events carry the actor, organisation (where applicable), target, metadata, and a timestamp.

Immutability is enforced in depth: the model rejects updates and deletes in application code, RLS restricts row visibility to the event's organisation (or global events with no organisation), and the runtime database role holds no `UPDATE` or `DELETE` privilege on the table. Audit metadata deliberately excludes passwords, raw tokens, and secrets.

## 6. API structure and documentation

The API is URL-versioned under `/api/v1/`. OpenAPI documentation is generated with drf-spectacular at `/api/v1/schema/`, with Swagger UI at `/api/v1/docs/`. All function views carry explicit schema annotations; schema generation completes with exit code 0 and no errors (28,428 bytes).

| Group | Endpoints |
|---|---|
| Health | `GET /health/`, `GET /api/v1/health/` |
| Identity | `GET auth/csrf`; `POST auth/register`, `auth/login`, `auth/logout`, `auth/verify-email`, `auth/resend-verification`, `auth/password-reset`, `auth/password-reset/confirm`, `auth/change-password`; `GET\|PATCH auth/me` |
| Organisations | `POST organisations`; `GET\|PATCH organisations/{id}`; `POST organisations/{id}/suspend\|reactivate\|close`; `GET organisations/{id}/members`; `POST organisations/{id}/members/{mid}/revoke\|suspend\|reactivate`; `POST organisations/{id}/members/{mid}/roles`; `DELETE organisations/{id}/members/{mid}/roles/{role_id}`; `POST organisations/{id}/invitations`; `POST invitations/accept`; `GET\|POST organisations/{id}/roles`; `PATCH\|DELETE organisations/{id}/roles/{role_id}`; `GET organisations/{id}/audit` |
| Caller context | `GET me/organisations`; `POST me/switch-organisation`; `GET permissions` |

Request schemas are precise. Response bodies produced by the service layer are currently documented as generic objects; dedicated response serializers are a planned refinement and do not affect runtime behaviour.

## 7. Infrastructure and database configuration

- Docker Compose provides PostgreSQL 16 (`postgres:16-alpine`) and Redis 7 (`redis:7-alpine`). The PostgreSQL host port is parameterised as `POSTGRES_HOST_PORT` (default 5432); on the development machine used for verification it was set to 5440 because host port 5432 is held by an unrelated project container.
- First database initialization provisions `agriflow_owner` and `agriflow_app` with least-privilege attributes and default privileges for owner-created tables and sequences.
- The Compose backend service runs as `agriflow_app` and applies migrations as `agriflow_owner`.
- Environment configuration is placeholder-based (`.env.example`); no real secrets are committed. Development passwords exist only as documented local defaults in the initialization script and example file.
- GitHub Actions (`.github/workflows/ci.yml`) provisions both roles, runs Django checks and migration consistency as the owner, applies migrations as the owner, and then runs the backend test suite as `agriflow_app` with `RUN_RLS_TESTS=1` against PostgreSQL. Existing frontend (lint, typecheck, test, build) and Compose-configuration jobs are preserved unchanged.

## 8. Automated testing and verification evidence

Verification was executed on 2026-12-15 (Python 3.13 virtual environment; Docker Engine 29.10.1, Compose v5.8.1; PostgreSQL 16 and Redis 7 via the project Compose configuration).

| Check | Result |
|---|---|
| `ruff check .` | Pass |
| `manage.py check` | 0 issues |
| `manage.py makemigrations --check --dry-run` | No changes detected |
| `manage.py spectacular --file <schema>` | Exit 0; 0 errors; 28,428-byte schema |
| Migrations as `agriflow_owner` against PostgreSQL 16 | All migrations applied successfully |
| RLS catalogue inspection (`pg_class`) | ENABLE + FORCE confirmed on all 7 tenant tables |
| Backend pytest on PostgreSQL as `agriflow_app` with `RUN_RLS_TESTS=1` | **27 passed in 49.37s** |
| Backend pytest on the SQLite fallback | **20 passed, 7 skipped in 32.45s** (RLS tests skip without PostgreSQL) |

Test coverage includes: user creation and email normalization; registration, login, logout and profile; verification-token expiry handling and single-use enforcement; password-reset enumeration safety, expiry and reuse rejection; multi-organisation membership; organisation lifecycle transitions; invitation creation and acceptance including wrong-email and wrong-account rejection; RBAC enforcement for members without administrative permissions; rejection of privilege-escalation attempts (self-promotion and Owner-role-by-invitation); last-owner protection; organisation switching; non-member and guessed-UUID denial; and PostgreSQL security tests covering cross-tenant read isolation (ORM and raw SQL), cross-tenant INSERT rejection, UPDATE/DELETE affecting zero rows, missing-context denial, own-memberships-only visibility under user context, connection-reuse context non-leakage across tenant switches, audit append-only enforcement for the runtime role, ENABLE/FORCE catalogue assertions, and runtime-role assertions (`current_user = agriflow_app`, `rolbypassrls = false`, `rolsuper = false`).

The frontend was not modified by PR-A; its checks are exercised by the unchanged CI frontend job on the pull request. No result is reported here for any check that was not executed.

## 9. Delivery state

| Item | State |
|---|---|
| Branch | `feat/phase1-identity-tenancy-backend` |
| Base commit | `990e21a` on `main` |
| Implementation head | `cea977c` |
| `main` | Unmodified |
| Remote status | Branch not pushed; no pull request open; GitHub Actions not yet run for this branch |
| Repository visibility | Unchanged (public) |
| Licence | Proprietary; no open-source licence file added (see `docs/legal/PROPRIETARY-NOTICE.md`) |

CI configuration is complete and ready to execute on push; a passing CI result must not be claimed until that run exists.

## 10. Limitations and production-readiness considerations

The following items are known, deliberate limitations of the PR-A scope. None is represented as production-complete:

1. **Email delivery** uses the development console backend (locmem under test). A transactional email provider, templates, and domain authentication are required for production. Tokens are never exposed through API responses.
2. **Authentication throttling** uses a local-memory cache suitable for single-process development. Production requires a shared Redis-backed cache across processes.
3. **Background processing:** no Celery workers or tasks are configured in PR-A. The tenant-context helper exists for future jobs, but worker tenant isolation is unimplemented and untested until workers are introduced.
4. **Database role hardening:** `agriflow_app` holds `CREATEDB` locally so the test runner can create test databases. Production provisioning must revoke it.
5. **Test-database ownership nuance:** pytest-django creates and migrates the test database as the connecting user. `FORCE ROW LEVEL SECURITY` keeps DML subject to policies in that configuration, and CI separately proves the owner-migration production path; the distinction is documented here to avoid overstating the test topology.
6. **OpenAPI response schemas** are generic for service-layer responses. Request schemas are exact; typed response serializers are a scheduled refinement.
7. **Federated identity:** OIDC/JWT are deferred by approved decision. The schema reserves the required fields; no federation endpoint exists.
8. **Unresolved product decisions** remain open in `docs/architecture/UNRESOLVED-QUESTIONS.md` (Q4–Q10, Q12–Q14), including storage provider selection, payment channels, pricing, pilot-customer validation evidence, applicable Malawi legal review (release-blocking for regulated claims), deployment target and backup strategy, inventory valuation, the offline synchronization protocol, and search selection. Q1, Q2, Q3, and Q11 are closed (ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0011).
9. **Local host-port conflict:** on the verification machine, host port 5432 is occupied by an unrelated project database container. AgriFlow development uses `POSTGRES_HOST_PORT=5440` there; the parameterised default remains 5432.

## 11. Implementation commits

| Commit | Subject |
|---|---|
| `6a35f9f` | docs(adr): accept identity, tenancy and API decisions; record proprietary IP policy |
| `7cd5064` | feat(identity): add Django-managed identity with hashed expiring tokens |
| `eaa4c90` | feat(organizations): add organisations, memberships, invitations and org-scoped RBAC |
| `70e3d6f` | feat(tenancy): add transaction-local tenant context, Postgres RLS and append-only audit |
| `1e8c43f` | chore(infra): parameterise Postgres host port, provision DB roles, run CI tests as agriflow_app |
| `24dcafc` | docs: record Phase 1 PR-A backend status and verified evidence |
| `cea977c` | docs(phase1): add PR-A agent report with verified evidence and PR-B instructions |

Subsequent documentation revisions do not alter implementation history. The authoritative record of delivered behaviour is the code, migrations, and tests at the commits above, together with ADRs 0003–0006 and 0011.
