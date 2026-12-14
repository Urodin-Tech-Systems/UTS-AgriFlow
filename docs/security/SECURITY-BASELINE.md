# Security Baseline

Security is foundational and release-blocking.

- Authentication and account recovery must use secure, reviewed mechanisms.
- Authorization is deny-by-default and enforced server-side.
- Organisation membership and roles are checked on every tenant-owned operation.
- Tenant context is verified and applied within database transactions.
- PostgreSQL RLS provides defence in depth; it does not replace application authorization.
- Connection pooling and background jobs must not leak tenant context.
- Sensitive administrative support access is justified, restricted, and audited.
- Secrets are never committed.
- Use synthetic data in development.
- Test cross-tenant access attempts, object-level authorization, and privilege boundaries.
- Financial and stock operations require transaction safety and auditable correction mechanisms.
- Offline submissions require idempotency and explicit conflict resolution.
