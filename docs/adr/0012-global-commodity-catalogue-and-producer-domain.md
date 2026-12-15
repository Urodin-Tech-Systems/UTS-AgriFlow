# ADR-0012 — Global commodity catalogue and organisation-owned producer domain

**Status:** Accepted (Phase 2, 2026-12-15)
**Scope:** `commodities` and `suppliers` Django apps; PostgreSQL tables `commodities_*`, `suppliers_*`.

## Context

Phase 2 introduces the first agricultural domain foundation for commodity
traders and aggregators: a reusable commodity catalogue (categories,
commodities, measurement units and conversions, grades, quality
attributes), plus organisation-owned producer/supplier profiles,
production locations and basic production records. The architecture
baseline (AGF-ARCH-001, `docs/database/DOMAIN-MODEL.md`) requires global
reference data to be distinguishable from tenant-owned records, never
duplicated per organisation.

## Decision

1. **Global catalogue (`commodities` app).** Categories, commodities,
   units, unit conversions, grades, quality attributes and per-commodity
   attribute links are platform-owned reference data with no
   organisation foreign key. They are seeded by the initial migration
   (owner-run) and are read-only for the runtime role:
   `ENABLE` + `FORCE ROW LEVEL SECURITY` with a permissive `FOR SELECT`
   policy, `GRANT SELECT, REFERENCES` and `INSERT/UPDATE/DELETE` revoked
   for `agriflow_app` when it is not the table owner. Read endpoints
   additionally require an authenticated user with an active membership
   in an active organisation. `REFERENCES` (not data modification) is
   granted so PostgreSQL FK lock checks (`FOR KEY SHARE`) succeed when
   tenant tables reference catalogue rows.

2. **Tenant-owned domain (`suppliers` app).** `Producer`,
   `ProducerCommodity`, `ProductionLocation` and `ProductionRecord`
   carry `organisation_id`, run inside transaction-local
   `tenant_context`, and are covered by `ENABLE` + `FORCE` RLS with a
   `tenant_isolation` policy on `organisation_id` (missing context
   denies all access). API services verify active membership and the
   relevant permission before any query.

3. **Permissions.** Phase 2 adds `catalogue.view`, `producer.view`,
   `producer.manage`, `production.view`, `production.manage` to the
   catalogue in `organizations/permissions.py` and to system-role
   templates. A data migration (`organizations 0002`) backfills the new
   permissions onto pre-existing system roles (temporarily disabling
   RLS on `organizations_rolepermission` only, owner DDL, re-enabled
   immediately).

4. **Visibility.** `Producer.is_public_profile` defaults to `False`.
   No public/marketplace exposure is implemented in Phase 2; the flag
   is an explicit publication control only.

5. **Deletion.** Producers and production records are archived
   (`DELETE` sets status `archived`; public flags cleared), not hard
   deleted. Production locations referenced by records cannot be
   deleted.

## Consequences

- Organisations cannot create divergent private commodity definitions;
  future catalogue changes are platform migrations/seeds.
- Quantity/unit handling stays extensible: `UnitConversion` is explicit
  and optionally commodity-scoped; no crop is hardcoded in domain logic.
- RLS test caveat: `transaction=True` test teardowns flush all tables,
  including the catalogue seed, and the runtime role cannot reseed
  under the SELECT-only policy. The catalogue RLS test therefore runs
  first in `tests/security/test_phase2_rls.py`.

## Alternatives rejected

- Per-organisation commodity definitions (duplication, drift).
- Runtime-writable catalogue via API (new write surface and audit needs
  for reference data; deferred until a catalogue-admin requirement exists).
- Extending the marketplace/procurement modules in this phase (out of scope).
