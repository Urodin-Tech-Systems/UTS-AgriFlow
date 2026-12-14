# ADR-0002 Django application boundaries
- Status: **Accepted** (foundation layout from §21.1/§3.5) · Date: 2026-12-14
## Decision
One Django app per domain (`identity, organizations, subscriptions, commodities, suppliers, marketplace, procurement, aggregation, warehousing, logistics, finance, intelligence, integrations`) + `core` platform services (audit, tenancy, files, notifications). Each app owns models/services/permissions/tests. Only `core`+`config` have code in Phase 0; other scaffold dirs stay placeholders until their phase.
## Consequences
Cross-domain writes go through owning app's service layer; reporting reads via authorised queries/views. Prevents view-logic sprawl (§3.5).
