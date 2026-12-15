# ADR-0006 API versioning & OpenAPI
- Status: **Accepted** (Q3 approved 2026-12-14) · Date: 2026-12-14, updated 2026-12-15
## Decision
URL-based versioning with base path `/api/v1/` for all domain APIs. OpenAPI (drf-spectacular) served at `/api/v1/schema/` and Swagger UI at `/api/v1/docs/`. Additive changes within a version; a new `/api/v2/` only for genuine breaking changes.
