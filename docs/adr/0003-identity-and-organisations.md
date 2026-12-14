# ADR-0003 Identity, organisations, memberships & RBAC
- Status: **Accepted in principle** (§2, §4.1–4.2); mechanism detail **Proposed** pending Q1 · Date: 2026-12-14
## Decision
Global `User` identity; `Organisation` tenant root; `OrganisationMembership` join with org-scoped roles; predefined roles (Owner…General Member, §2.4) plus custom roles; permissions catalogue `module.resource.action`; platform-admin role fully separate. Progressive verification levels gate sensitive actions only.
## Open detail (Q1)
Session vs token auth, MFA — owner approval required before Phase 1 implementation. Skeleton currently uses DRF SessionAuthentication + IsAuthenticated default (deny-by-default) as a safe placeholder, not a final decision.
