# ADR-0006 API versioning & OpenAPI
- Status: **Proposed** (URL-prefix detail) · Date: 2026-12-14
## Decision (proposed)
`/api/v1/...` URL prefix (skeleton already exposes `/api/v1/health/`), drf-spectacular OpenAPI at `/api/schema/` + Swagger at `/api/docs/`; additive-only changes within a version; breaking change ⇒ new version + deprecation window. Alternative considered: media-type versioning (rejected for mobile/PWA simplicity unless Q3 decides otherwise).
