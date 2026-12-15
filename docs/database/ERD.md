# AgriFlow ERD (initial logical model)

Mermaid source — render in any Mermaid viewer. `org_id` on tenant entities is the RLS tenancy key (ADR-0004). Phase annotations match AGF-ARCH-001 §22.

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : has
    ORGANISATION ||--o{ MEMBERSHIP : contains
    ORGANISATION ||--o{ ROLE : defines
    ROLE ||--o{ ROLE_PERMISSION : grants
    PERMISSION ||--o{ ROLE_PERMISSION : in
    MEMBERSHIP ||--o{ MEMBERSHIP_ROLE : assigned
    ROLE ||--o{ MEMBERSHIP_ROLE : assigned
    ORGANISATION ||--|| SUBSCRIPTION : subscribes
    SUBSCRIPTION_PLAN ||--o{ SUBSCRIPTION : defines
    SUBSCRIPTION ||--o{ MODULE_ENTITLEMENT : grants
    MODULE ||--o{ MODULE_ENTITLEMENT : entitled
    MODULE ||--o{ MODULE_DEPENDENCY : requires
    USER ||--o| FARMER_PROFILE : is
    FARMER_PROFILE ||--o{ SUPPLIER_RELATIONSHIP : participates
    ORGANISATION ||--o{ SUPPLIER_RELATIONSHIP : owns
    COMMODITY ||--o{ PRODUCE_LISTING : listed
    USER ||--o{ PRODUCE_LISTING : publishes
    ORGANISATION ||--o{ PROCUREMENT_CAMPAIGN : runs
    PROCUREMENT_CAMPAIGN ||--o{ DELIVERY_RECORD : receives
    SUPPLIER_RELATIONSHIP ||--o{ DELIVERY_RECORD : delivers
    COLLECTION_CENTRE ||--o{ DELIVERY_RECORD : at
    DELIVERY_RECORD ||--o{ QUALITY_INSPECTION : inspected
    DELIVERY_RECORD ||--o{ LOT_CONTRIBUTION : contributes
    AGGREGATION_LOT ||--o{ LOT_CONTRIBUTION : comprises
    AGGREGATION_LOT ||--o{ WAREHOUSE_BATCH : received_as
    ORGANISATION ||--o{ WAREHOUSE : operates
    WAREHOUSE ||--o{ WAREHOUSE_BATCH : stores
    WAREHOUSE_BATCH ||--o{ INVENTORY_MOVEMENT : moves
    WAREHOUSE_BATCH ||--o{ CONSIGNMENT : dispatched_in
    CONSIGNMENT ||--o| DELIVERY_CONFIRMATION : confirmed_by
    DELIVERY_RECORD ||--o{ SUPPLIER_PAYABLE : obligates
    INVOICE ||--o{ PAYMENT_ALLOCATION : settled_by
    PAYMENT ||--o{ PAYMENT_ALLOCATION : allocates
    ORGANISATION ||--o{ AUDIT_EVENT : audits
    ORGANISATION ||--o{ SYNC_MUTATION : syncs
```

Full entity/attribute detail: `DOMAIN-MODEL.md`. Phase 1 implements identity/organisation/subscription foundations + RLS; business entities land per phase with migrations and tenant-isolation tests.

## Phase 3 implemented entities (ADR-0013)

```mermaid
erDiagram
    ORGANISATION ||--o{ PROCUREMENT_REQUIREMENT : owns
    PROCUREMENT_REQUIREMENT ||--o{ REQUIREMENT_LINE : contains
    COMMODITY ||--o{ REQUIREMENT_LINE : referenced_by
    REQUIREMENT_LINE ||--o{ SOURCING_RECORD : tracked_by
    REQUIREMENT_LINE ||--o{ DELIVERY_RECORD : fulfilled_by
    PRODUCER ||--o{ SOURCING_RECORD : sourced_from
    PRODUCTION_LOCATION ||--o{ SOURCING_RECORD : at
    ORGANISATION ||--o{ AGGREGATION_BATCH : owns
    AGGREGATION_BATCH ||--o{ COLLECTION_RECORD : collects
    AGGREGATION_BATCH ||--o{ DELIVERY_RECORD : linked_from
    PRODUCER ||--o{ COLLECTION_RECORD : collected_from
    PRODUCTION_LOCATION ||--o{ COLLECTION_RECORD : at
```

Procurement/aggregation tables are tenant-owned under ENABLE+FORCE RLS. `DeliveryRecord` and `CollectionRecord` are traceability records; they do not create inventory or financial entries in Phase 3.
