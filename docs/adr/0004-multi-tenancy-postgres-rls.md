# ADR-0004 Multi-tenant PostgreSQL & RLS
- Status: **Accepted architecture** (§3.7, §33); SQL mechanics **Proposed** pending Q2 · Date: 2026-12-14
## Decision
Shared DB, `organisation_id` on TenantOwned rows; app verifies membership server-side, then sets transaction-local context (`SELECT set_config('app.current_org', …, true)` / `SET LOCAL`) inside every tenant transaction; RLS policies `USING (organisation_id = current_setting('app.current_org')::uuid)` for tenant roles; no client-supplied tenant trust; Celery tasks receive explicit org id and set context; platform/migration bypass is a separate restricted DB role, audited. Connection pooling: transaction-scoped SET LOCAL only (safe with PgBouncer transaction mode; verify in Phase 1 tests).
## Consequences/verification
Cross-tenant access tests (read/write/guessed-id/stale-context/background-job) are merge-blocking (§23.3). RLS is defence-in-depth, never a substitute for authorization.
