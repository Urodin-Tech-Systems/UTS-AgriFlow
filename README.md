# UTS AgriFlow

**Connecting Agricultural Markets. Powering Agricultural Trade.**

UTS AgriFlow is a modular agricultural commerce and supply-chain management platform developed by Urodin Tech Systems (UTS), initially for Malawi, with a path to Southern Africa and wider African markets.

The product connects agricultural commerce with the operational systems needed to execute trade: supplier discovery, procurement, aggregation, quality inspection, warehousing, logistics, delivery, and financial reconciliation.

## Product direction

AgriFlow is both:
- An agricultural commerce network for producers, buyers, suppliers, cooperatives, traders, processors, exporters, and service providers.
- An independently useful operational platform for organisations that need procurement, aggregation, warehouse, logistics, and financial capabilities without being required to publish to the public marketplace.

The commercial direction is a hybrid model: organisation SaaS subscriptions and module entitlements, complemented by validated transaction and service revenue where appropriate.

## Architecture baseline

The approved product and architecture authority is [AGF-ARCH-001](docs/architecture/AGF-ARCH-001_UTS-AgriFlow_Master_Product_Strategy_and_Architecture.md) (v1.1).

- Architecture: modular monolith, multi-tenant SaaS, API-first.
- Frontend: Next.js, React, TypeScript, Tailwind CSS.
- Backend: Python, Django, Django REST Framework.
- Database: PostgreSQL with Row-Level Security as defence in depth.
- Supporting services: Redis, Celery, S3-compatible object storage, Docker, GitHub Actions.
- API contract: OpenAPI.
- Initial deployment: centrally hosted SaaS; future hybrid/on-premises options require separate design and validation.

Technology versions and dependencies will be pinned after compatibility review. Do not introduce microservices without an approved ADR.

## Repository layout

- `apps/backend` — Django platform and domain applications.
- `apps/frontend` — Next.js web application.
- `infrastructure` — container, deployment, monitoring, and operational assets.
- `docs` — product, architecture, decisions, database, API, security, development, testing, deployment, and operations documentation.
- `tests` — cross-domain integration, security, and end-to-end tests.

## Development status

**Current milestone: Phase 5 — Identity & Account Communication Enhancements.**

Phases 0–4 are implemented and merged. Phase 5 is being developed on feat/phase5-identity-communication; it adds transactional email infrastructure, shared authentication throttling, optional organisation-domain verification, and invitation-aware onboarding. Phase 5 is not yet merged or released. Its implementation and outstanding verification gates are recorded in [PROJECT_STATUS.md](PROJECT_STATUS.md) and [the Phase 5 implementation report](docs/development/PHASE5-IDENTITY-COMMUNICATION-IMPLEMENTATION.md).

Development follows:

**PLAN → REVIEW → APPROVE → BUILD → VERIFY → DOCUMENT → COMMIT**

See [AGENTS.md](AGENTS.md), [project status](PROJECT_STATUS.md), and [implementation log](IMPLEMENTATION_LOG.md).

## Getting started

Use the environment and local setup instructions in [docs/development/LOCAL-SETUP.md](docs/development/LOCAL-SETUP.md). The current Compose stack includes PostgreSQL and Redis, with backend, frontend, Celery worker and Celery beat services under the app profile. Configure real email provider credentials only through deployment environment variables or secrets; .env.example contains placeholders only.

```bash
cp .env.example .env        # placeholders only — synthetic data only
docker compose up -d db redis
cd apps/backend && python -m venv .venv && pip install -r requirements-dev.txt && python manage.py migrate && python manage.py runserver
cd apps/frontend && npm ci && npm run dev
```
Full steps: [docs/development/LOCAL-SETUP.md](docs/development/LOCAL-SETUP.md). Environment audit: [docs/development/ENVIRONMENT-AUDIT-2026-12-14.md](docs/development/ENVIRONMENT-AUDIT-2026-12-14.md).

## Product governance

- Preserve the approved architecture and domain boundaries.
- Treat tenant isolation, auditability, traceability, data integrity, and offline reliability as foundational requirements.
- Individual identities are global; organisation-owned operational records are tenant-scoped.
- Public marketplace visibility must be explicit; it must not bypass tenant controls.
- Never claim a capability or test is complete without implementation evidence.
- Do not commit credentials, secrets, real customer records, or sensitive personal data.
