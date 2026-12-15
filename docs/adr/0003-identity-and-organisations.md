# ADR-0003 Identity, organisations, memberships & RBAC
- Status: **Accepted** (Q1 approved 2026-12-14; implemented Phase 1 PR-A) · Date: 2026-12-14, updated 2026-12-15
## Decision
Global `User` (UUID PK, email `USERNAME_FIELD`, Django-managed, custom model in `identity` app). `Organisation` is the tenant root. `Membership` joins user↔organisation with its own status; permissions are scoped per membership via org-scoped `Role`/`RolePermission`/`MembershipRole`. Predefined system roles (Owner, Administrator, Manager, plus function roles and General Member) are seeded per organisation; custom roles allowed. Platform administration (`is_staff`/superuser) is separate from organisation administration.
## Authentication boundary (OIDC-ready)
Django session authentication (HttpOnly cookie + CSRF) for browser clients. `identity` owns authentication; `organizations` owns authorisation — an authenticated user has no organisation access until an active membership + role grants it. Optional `external_idp`/`external_subject` columns reserve the OIDC subject/linkage boundary; no OIDC/JWT code in Phase 1.
## Email verification policy
Login is permitted for unverified accounts (basic participation must not be blocked, AGF §2.5). Creating an organisation requires a verified email. Invitation acceptance requires an authenticated account whose normalised email matches the invitation.
## Consequences
Custom user model must land before production data (done in Phase 1). Every organisation-scoped request re-verifies active membership server-side; client-supplied organisation IDs are never trusted alone.
