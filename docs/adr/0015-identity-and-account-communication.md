# ADR-0015: Identity and Account Communication

- **Status:** Accepted
- **Date:** 2026-12-17
- **Scope:** Phase 5 identity and account communication

## Context

AgriFlow already has a single custom UUID user model, session-based authentication, email verification, password reset, organisation memberships, invitation tokens, tenant-scoped permissions and PostgreSQL row-level security. Account communication must strengthen those capabilities without introducing a second identity system or weakening the existing membership boundary.

The application needs dependable transactional email, protection against automated authentication abuse, support for organisation-owned email domains, and onboarding for both new and existing invitees. Personal email addresses must remain valid, and organisation-domain ownership must not silently grant access.

## Decisions

### 1. Transactional email uses a durable outbox

Authentication and invitation services enqueue messages in a persistent EmailOutbox. A Celery worker delivers them through a provider abstraction supporting Django's configured email backend/SMTP, Brevo and Resend. Provider selection and credentials are deployment configuration, never stored in source control.

Delivery uses row-locked claims, claim-token fencing and expiring leases. Failures are retried with bounded backoff; a periodic recovery task requeues eligible failed or abandoned work. Successful delivery clears stored message bodies so one-time bearer tokens are not retained in the outbox after dispatch. Delivery is at-least-once: providers and consumers must tolerate a retry after an uncertain network outcome.

### 2. Public authentication actions use shared, privacy-preserving throttling

Registration, verification/resend, password-reset and public invitation inspection use Django's shared cache. Independent action/IP and action/email counters use HMAC-derived keys; raw email addresses and IP addresses are not written into cache keys. Production Compose requires Redis-backed cache and fails closed if shared rate-limit storage is unavailable. Local DEBUG development may use the configured development fallback.

### 3. Organisation domains prove ownership only

An organisation may optionally register a domain and prove control by publishing a random DNS TXT challenge at _agriflow-verification.<domain>. Only the challenge hash is stored. Domain records are tenant-isolated using ENABLE+FORCE PostgreSQL RLS and the existing app.current_org context.

A verified domain is evidence of domain ownership; it does not create users, memberships, roles or permissions. No domain-based automatic membership or permission grant is permitted. Users may continue to register and receive invitations using personal email providers.

### 4. Invitations remain the only membership-onboarding mechanism

An invitation is bound to its normalised email address, organisation, optional role, hashed single-use token and expiry. Inspection does not activate membership. A new invitee may register with the invitation token, verify their email, authenticate and explicitly accept. Existing users authenticate with the invited address and explicitly accept. Acceptance requires verified email and an exact email match.

Invitation inspection is public but rate-limited. Listing, creation and revocation remain protected by existing organisation membership and permission checks. Domain verification is not a substitute for invitation acceptance.

### 5. Delivery workers are separate Compose services

Celery worker and beat run under the application profile using the runtime database role and shared Redis broker/cache. The backend exposes a health check after database migrations and worker/beat wait for backend health before starting.

## Consequences

- Authentication tokens and invitation tokens remain hashed in their source models; raw tokens are sent only through transactional messages.
- Email provider outages do not block account creation or password-reset request handling; pending outbox rows remain recoverable.
- Deployments must configure a verified sender identity, provider credentials, Redis and the public frontend origin.
- PostgreSQL RLS and concurrency tests are required before release; SQLite tests do not prove tenant isolation.
- Operators must monitor failed/dead outbox messages and Celery worker/beat health.
- Live DNS verification and provider delivery require controlled external test resources and are not implied by unit tests.

## Security invariants

1. One AgriFlow user identity; no parallel identity store.
2. No raw bearer token stored in the outbox after successful delivery.
3. No raw email/IP values in authentication rate-limit cache keys.
4. Domain verification never grants membership or permissions.
5. Invitation acceptance requires a verified account with the exact invited email.
6. Tenant-scoped domain data is always queried and mutated within tenant context.
