# UTS AgriFlow — Engineering Instructions

## Authority

The approved architectural baseline is `docs/architecture/AGF-ARCH-001_UTS-AgriFlow_Master_Product_Strategy_and_Architecture.md` (AGF-ARCH-001, v1.1). Read the relevant sections before planning or implementing. If a requirement is unclear, inspect the source and record the uncertainty; do not silently replace it with generic assumptions.

AgriFlow is an independent UTS product. It may learn from MOVA's modular product usability and OpsPilot's multi-tenant engineering, security, auditability, and infrastructure discipline. Do not copy their business domains, data models, or architectures wholesale.

## Approved initial stack

- Frontend: Next.js, React, TypeScript, Tailwind CSS.
- Backend: Python, Django, Django REST Framework.
- Database: PostgreSQL; PostgreSQL RLS is a required additional isolation boundary.
- Cache/background processing: Redis and Celery.
- File storage: S3-compatible object storage.
- Containers: Docker.
- API documentation: OpenAPI.
- CI/CD: GitHub Actions.

Pin versions only after checking compatibility and supported releases. Avoid unnecessary dependencies.

## Architecture rules

- Modular monolith initially; no microservices without an approved ADR.
- API-first; business rules belong in backend services, not frontend-only logic.
- Keep domain responsibilities and data ownership boundaries explicit.
- Global individual identities are distinct from organisation workspaces and memberships.
- A user may belong to multiple organisations; roles and permissions are scoped to each membership.
- Organisation-owned records are tenant-scoped.
- Enforce tenancy through verified membership, server-side authorization, transaction-scoped tenant context, database constraints, and PostgreSQL RLS.
- Never trust client-supplied tenant context.
- Ensure pooled database connections cannot leak tenant context.
- Background jobs must establish explicit tenant context.
- Public marketplace records require explicit publication and visibility rules.
- Module entitlements are enforced by backend services; hiding UI controls is not enforcement.
- Deactivating a module must not erase historical records.
- Financial and inventory corrections must be auditable; do not silently overwrite posted commercial history.
- Preserve traceability from supplier contribution through procurement, collection, aggregation, warehousing, dispatch, delivery, and settlement.
- Offline submissions require idempotency and explicit conflict handling; never silently overwrite conflicting commercial records.

## Security and privacy

- Deny by default; authorize every sensitive API operation and resource.
- Apply least privilege to platform support access and audit interventions.
- Validate inputs; protect against OWASP application risks.
- Keep secrets out of source control. Commit placeholders only.
- Use synthetic development and demo data.
- Minimise personal data and follow applicable privacy requirements.
- Do not claim regulated payment, financial, or warehouse-receipt functionality without validated legal and provider arrangements.

## Working protocol

### PLAN
Inspect the repository, read this file and relevant architecture documents, identify affected domains, dependencies, risks, tests, and acceptance criteria. Do not modify files.

### REVIEW / APPROVE
Present material decisions, trade-offs, and a bounded implementation plan. Architecture changes require explicit approval.

### BUILD
Implement only approved scope. Keep changes coherent, add tests, update docs, run validation, and report actual outcomes. Do not silently expand scope.

### VERIFY
Verify behaviour, permissions, tenant isolation, database behaviour, business calculations, tests, regressions, and documentation. Code generation alone is not verification.

### DOCUMENT / COMMIT
Update `PROJECT_STATUS.md`, `IMPLEMENTATION_LOG.md`, and relevant documentation. Use Conventional Commits. Report commit reference and clean/dirty working-tree state.

## Prohibited shortcuts

- No tenant filtering only in frontend code.
- No bypassing RLS or authorization to make tests pass.
- No premature implementation of all business modules.
- No microservices without an approved ADR.
- No unvalidated payment integrations.
- No fabricated test results or feature-completion claims.
- No secrets, real customer data, or credentials in Git.
- No changes to accepted architecture without an ADR and approval.
