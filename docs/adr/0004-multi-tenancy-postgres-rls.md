# ADR-0004 Multi-tenant PostgreSQL & RLS
- Status: **Accepted** (Q2 approved 2026-12-14; implemented Phase 1 PR-A) · Date: 2026-12-14, updated 2026-12-15
## Decision
Shared PostgreSQL DB; tenant-owned tables carry `organisation_id`. Application authorisation (verified active membership + permission) runs first, then the service layer opens a transaction and sets transaction-local context with `set_config('app.current_org', …, true)` (plus `app.current_user`/`app.current_email` for membership/invitation resolution). RLS policies compare `organisation_id` to that setting; missing/empty setting denies (no rows, writes rejected). `ENABLE` + `FORCE ROW LEVEL SECURITY` on every tenant table.
## Database roles
`agriflow_owner` owns schema/DDL and runs migrations. `agriflow_app` (runtime) is `LOGIN NOBYPASSRLS`, non-superuser, no DDL; default privileges grant it DML only. Audit table grants are INSERT/SELECT only. `CREATEDB` is granted to `agriflow_app` **only** in local/CI test provisioning (pytest-django creates the test DB as the connecting user) and must be removed in production provisioning.
## Pooling & background jobs
Transaction-local settings die at transaction end, so pooled connections cannot leak context between requests. `core.tenancy.tenant_context()` is the reusable helper future Celery tasks must use with an explicit organisation id. No tenant Celery tasks exist yet in Phase 1 (email is sent synchronously; see report limitations).
## Verification
Cross-tenant read/insert/update/delete, missing-context, guessed-UUID, raw-SQL and connection-reuse tests require PostgreSQL as `agriflow_app` (`RUN_RLS_TESTS=1`); they skip (with reason) on SQLite and are authoritative in CI.
