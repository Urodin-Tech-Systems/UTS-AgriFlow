# ADR-0005 Authentication & authorization
- Status: **Accepted** (Q1 approved 2026-12-14; supersedes the Phase 0 proposal) · Date: 2026-12-14, updated 2026-12-15
## Decision
Django session authentication with secure HttpOnly cookies and CSRF protection (DRF `SessionAuthentication`); same-origin frontend proxy (PR-B) keeps cookies first-party. Passwords use Django validators + PBKDF2 hashing. Single-use, expiring, hash-stored tokens for email verification and password reset; password-reset requests are enumeration-safe. Login throttling per (IP, email) via cache.
## Consequences
JWT/OIDC are deferred, not rejected: the `identity`/`organizations` split and external-identity columns keep that boundary clean. Authorisation is deny-by-default: `IsAuthenticated` + verified active membership + explicit permission per organisation endpoint.
