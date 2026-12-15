# Phase 3 Design: Procurement & Aggregation Foundation

Status: implemented on `feat/phase3-procurement-aggregation` (PR target #5).

## Domain model summary

See `docs/adr/0013-procurement-and-aggregation-domain.md` for the binding
decisions. Entities: `ProcurementRequirement`, `RequirementLine`,
`SourcingRecord`, `DeliveryRecord`, `AggregationBatch`,
`CollectionRecord`. All organisation-owned, UUID primary keys, Decimal
quantities with database check constraints (`quantity > 0`), per-organisation
unique human-readable references (`REQ-...`, `AGG-...`), indexes on
organisation/status/commodity/date foreign keys.

## Lifecycle rules

- Requirement manual transitions: `draft -> open|cancelled|expired`;
  `open -> cancelled|expired`; `partially_fulfilled -> cancelled|expired`.
  `fulfilled`, `cancelled`, `expired` are terminal. `partially_fulfilled`
  and `fulfilled` are derived from received deliveries only.
- Sourcing: `planned -> committed -> received`; any non-terminal state may
  be `cancelled`; terminal states cannot change.
- Batch: `planned -> open -> closed`; `planned|open -> cancelled`.
  Collections are accepted only while a batch is `open`.
- Delivery/collection outcomes: `received|accepted` count toward totals;
  `rejected` records are retained for traceability and never count.

## API surface (all under `/api/v1/`, organisation-scoped)

- Procurement requirements: list/create, detail, PATCH (no status),
  `POST .../transitions`, `POST .../lines` (add line),
  `GET|POST .../sourcing-records`, `GET|PATCH .../sourcing-records/{id}`,
  `GET|POST .../deliveries`, `GET|PATCH .../delivery-records/{id}`.
- Aggregation batches: list/create, detail, PATCH (no status),
  `POST .../transitions`, `GET|POST .../collections`.

## Frontend

- `/app/procurement` -- organisation selector, requirements list, create
  form with dynamic line items, status filter.
- `/app/procurement/[id]` -- requirement detail with per-line delivered/
  remaining quantities, lifecycle transition actions, sourcing form/list,
  delivery form/list.
- `/app/aggregation` -- batches list, create form, status filter.
- `/app/aggregation/[id]` -- batch detail, collected totals, collection
  form/list, lifecycle actions.

All screens use the existing components, typed API services, session-based
active-organisation selection, and loading/empty/error/success states.
