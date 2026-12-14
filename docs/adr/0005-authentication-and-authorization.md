# ADR-0005 Authentication & authorization
- Status: **Proposed** — requires approval (Q1) · Date: 2026-12-14
## Options
(A) Django sessions + DRF SessionAuth (+CSRF), httpOnly cookies — simple, revocation easy, browser-first fit. (B) Short-lived JWT access + refresh rotation — better for PWA/mobile API clients, more revocation complexity. (C) External OIDC IdP — strongest security/MFA, vendor/cost dependency.
## Recommendation
Phase-gated: start (A) for web MVP with secure password hashing, rate-limiting, reset/revocation flows; design token boundary (API versioning ADR-0006) so (B)/(C) can be adopted for mobile/integrations without model changes. All options: deny-by-default permissions, object-level checks, entitlement checks in services.
## Consequences
Do not implement collection of credentials beyond Django auth in Phase 0/1 without this approval.
