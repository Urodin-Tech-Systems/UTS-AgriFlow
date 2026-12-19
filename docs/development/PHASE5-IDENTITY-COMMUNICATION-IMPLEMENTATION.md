# Phase 5 — Identity & Account Communication Implementation

**Date:** 2026-12-17
**Branch:** `feat/phase5-identity-communication`
**Base:** rebased onto origin/main at fc7db9e on 2026-12-19
**State:** Draft PR #9 open; rebased locally after Phase 6 merge; fresh CI pending; not merged.

## Scope delivered in this implementation pass

### Transactional email infrastructure

- Added a provider contract with Django's configured email backend/SMTP, Brevo and Resend adapters.
- Added a persistent `EmailOutbox` with deduplication keys, delivery status, attempt counters, claim tokens, leases, provider message IDs and failure metadata.
- Added Celery delivery and recovery tasks. Failed delivery uses bounded exponential retry timing; expired worker leases and broker-lost pending work are recovered by the periodic sweep.
- Delivery claims use row locks and fencing tokens to prevent stale workers from finalising a message claimed by another worker.
- Message bodies are cleared after successful delivery so one-time verification, reset and invitation tokens are not retained in the outbox after dispatch.
- Provider failures persist a safe exception class/code rather than provider response bodies or credentials.

### Authentication throttling

- Replaced process-local counters with hashed action/IP/email cache keys and Django's shared cache backend.
- Redis is configured as the shared cache for Compose application services.
- Production Compose backend/worker/beat set shared-cache enforcement and fail-closed behaviour. Local DEBUG mode can remain usable without Redis according to settings.

### Organisation domains

- Added `EmailDomain` and migrations, including a PostgreSQL ENABLE+FORCE RLS policy scoped to `app.current_org`.
- Domain ownership is challenged using a random, hashed token published as a DNS TXT record under `_agriflow-verification.<domain>`.
- Verification checks the live TXT value and challenge expiry. Domain ownership does not create memberships, assign roles or grant permissions.
- Public/personal email addresses remain supported; domain registration is optional.

### Invitations and onboarding

- Added public invitation inspection, authenticated invitation listing and revocation, and optional invitation-token registration.
- Invitation acceptance requires the authenticated user's email to match the invited address and requires verified email.
- New invitees can register using the invitation, receive a verification link that returns them to the invitation, verify, sign in and accept.
- Existing users can sign in and accept. Existing account identity, password and profile are not replaced.
- Membership and role creation remains an explicit invitation-acceptance action; no automatic domain-based membership is implemented.

### Frontend

- Added `/accept-invitation` with invitation inspection, email matching, sign-in and registration paths, and verified-user acceptance.
- Updated registration to carry invitation tokens and to direct new invitees through email verification.
- Updated email verification to honour a safe same-site post-verification path.
- Added organisation identity settings for invitation creation/revocation and DNS-domain challenge/verification.

## API additions

- `POST /api/v1/invitations/inspect` — public invitation inspection by invited email and token (rate-limited).
- `GET /api/v1/organisations/{id}/invitations/list` — list invitations.
- `POST /api/v1/organisations/{id}/invitations/{invitation_id}/revoke` — revoke pending invitation.
- `GET|POST /api/v1/organisations/{id}/email-domains` — list domains or create a DNS challenge.
- `POST /api/v1/organisations/{id}/email-domains/{domain_id}/verify` — verify the DNS challenge.
- `POST /api/v1/auth/register` accepts optional `invitation_token`.

All organisation operations remain behind existing membership/permission checks and tenant context. Architecture decisions are recorded in ADR-0015.

## Configuration

Compose reads the placeholders documented in the repository `.env.example`. Set a real sender identity and configure exactly one provider:
- Django/SMTP: `EMAIL_PROVIDER=django` with `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` and SMTP host/port/credentials.
- Brevo: `EMAIL_PROVIDER=brevo` and `BREVO_API_KEY`.
- Resend: `EMAIL_PROVIDER=resend` and `RESEND_API_KEY`.

Also set `DEFAULT_FROM_EMAIL` to a sender verified with the chosen provider and `FRONTEND_BASE_URL` to the deployed frontend origin. Keep all credentials in deployment secrets/environment variables; do not commit them.

## Verification evidence

Executed locally on 2026-12-17:
- Backend full SQLite-compatible pytest suite: **66 passed, 38 skipped**. The skipped tests are the existing PostgreSQL-only RLS/concurrency tests; they were not executed against SQLite.
- Focused organisation/invitation/domain integration suite: **14 passed**, including mocked DNS TXT success and mismatch cases.
- Email outbox delivery, failure, retry-deadline and provider-header unit tests: **4 passed**.
- Shared throttling tests (hashed keys and independent IP/email limits): **2 passed**.
- PostgreSQL email-domain RLS test added; skipped locally because SQLite cannot exercise PostgreSQL RLS.
- Django manage.py check: passed, 0 issues.
- makemigrations --check --dry-run: passed, no changes detected.
- Python compileall across backend apps: passed.
- Ruff ruff check .: passed.
- OpenAPI spectacular --validate: **0 errors**, 13 existing enum/operation-ID naming warnings.
- Frontend npm run typecheck: passed.
- Frontend npm run lint: passed.
- Frontend Vitest: **34 tests passed**.
- Frontend npm run build: passed; /accept-invitation and organisation identity settings were included in the production build.
- docker compose config --quiet: passed.

The Compose backend now has an HTTP health check; Celery worker and beat wait for backend health before starting, avoiding a race with initial database migrations.

## Verification still required

- PostgreSQL migrations and full suite as agriflow_app with RUN_RLS_TESTS=1, including the new email-domain RLS policy.
- PostgreSQL concurrency and cross-tenant domain-isolation checks.
- Docker Compose runtime validation of backend, Celery worker, Celery beat, Redis and PostgreSQL.
- Live SMTP/Brevo/Resend delivery and DNS TXT verification using a controlled domain.
- Authenticated browser walkthrough of new registration, verification, invitation acceptance, invitation revocation and domain management.
- Review GitHub CI on draft PR #9 after all checks complete.

The Docker CLI is installed, but the Docker Desktop Linux engine was not running during this implementation pass. Compose syntax was validated; containers were not started. No live email provider credentials or real DNS domain were available, so no live delivery or DNS verification is claimed.

## Release state

Committed as d5c2e5e, with documentation follow-ups 036d6e5 and 063cdcc, pushed to origin, and opened as draft PR #9 targeting main. GitHub CI is running. The recovery stash remains preserved; PR #8 and the Phase 4 merge history have not been modified. PR #9 has not been merged.


## Rebase and integration verification (2026-12-19)

After Phase 6 PR #10 and the warehouse-officer correction PR #11 merged, Phase 5 was rebased onto origin/main at fc7db9e. The rebase exposed parallel organizations migration leaves from Phase 5 and Phase 6. Added organizations.0007_merge_phase5_phase6, a no-op merge migration depending on both 0006_emaildomain_rls and 0006_restore_warehouse_officer_operations. This retains both histories and resolves Django's migration graph conflict.

Verification on the rebased worktree:
- PostgreSQL full suite as agriflow_app with RUN_RLS_TESTS=1: **110 passed in 218.42s**.
- Django system check: passed.
- makemigrations --check --dry-run: no changes detected.
- Migration plan: only the new merge migration remains pending on the existing local database.
- Ruff: passed.
- Frontend ESLint and TypeScript: passed.
- Vitest: **34 tests passed**.
- Next.js production build: passed (22 routes generated).
- Full and production npm audit: **0 vulnerabilities**.
- Docker Compose config: passed.
- OpenAPI spectacular validation: 0 errors and 13 existing naming warnings.

Still deferred / not claimed:
- Live email delivery remains deferred by the user; no live email was sent.
- DNS TXT ownership verification requires a controlled domain.
- Authenticated browser walkthrough for registration, email verification, invitation acceptance/revocation and domain management remains outstanding.
- The rebased branch still requires push and fresh GitHub Actions CI. PR #9 remains draft and unmerged.
