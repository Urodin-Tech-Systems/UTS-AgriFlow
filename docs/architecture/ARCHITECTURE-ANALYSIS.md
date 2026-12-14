# AGF-ARCH-001 analysis (Workstream B)

Source read completely: `AGF-ARCH-001_UTS-AgriFlow_Master_Product_Strategy_and_Architecture.md` v1.1 (3,250 lines, Parts I–XXII).

## Product essence
Hybrid agricultural commerce + operations SaaS for Malawi → Southern Africa. Useful as (a) marketplace network and (b) standalone per-organisation operational platform; marketplace publication is optional, never forced. Mlimi Direct = farmer-facing marketplace experience inside AgriFlow.

## Actors
Individuals (smallholder/commercial farmers, buyers, suppliers, agents, warehouse/logistics operators, drivers, consultants, traders) with global identity; organisations (cooperatives, traders, processors, exporters, warehouses, transporters, NGOs/programmes, commercial farms, input businesses) as tenant workspaces; platform administrators (separate, least-privilege, audited — no blanket customer-data access).

## Domains & boundaries (Part V, §4, §18)
Core (non-disableable): identity/auth, organisations/memberships/RBAC, subscriptions/entitlements, module management, notifications, audit, platform admin.
Business modules: marketplace, suppliers/farmers, procurement, aggregation/collection, warehousing/inventory, logistics, finance/reconciliation, intelligence/reporting; cross-cutting: commodities/measurements/currency, offline/PWA sync, search (PostgreSQL first), integrations (API-first, each provider validated before build).
Module dependencies must be explicit; deactivation never deletes history; entitlements enforced in backend services.

## Non-negotiables extracted
- Multi-tenancy from day one: verified membership + server authz + transaction-scoped tenant context + DB constraints + PostgreSQL RLS; pooled connections and Celery jobs must set explicit tenant context; never trust client tenant IDs; cross-tenant tests mandatory.
- Identity: one global individual → many organisation memberships; permissions scoped per membership; custom roles allowed.
- Traceability chain: Farmer → SupplierRelationship → ProcurementCampaign → DeliveryRecord → QualityInspection → AggregationLot → WarehouseBatch → Dispatch → BuyerDelivery → FinancialSettlement.
- Money/stock integrity: movement-based inventory, auditable corrections (no silent overwrite of posted history), duplicate-payment/idempotency guards, explicit unit conversions (preserve original unit+quantity, canonical store), MWK first with multi-currency support.
- Offline: PWA, server authoritative, idempotent queued submissions, explicit conflict flagging — never silent overwrite; sensitive ops (auth changes, payments, approvals, subscriptions) may require connectivity.
- Security/compliance: deny-by-default, OWASP, progressive verification; no regulated payment/warehouse-receipt claims without validated legal/provider arrangements (Malawi data-protection, tax, payments to be assessed).

## Roadmap implication (§22, §34)
Phase 0 foundations → 1 identity/org/RLS/audit → 2 subscriptions/modules → 3 agricultural foundation → 4 marketplace → 5 procurement/aggregation → 6 warehousing → 7 logistics → 8 finance → 9 intelligence → 10 offline/integrations → 11 hardening → 12 launch. Implementation priority order in §34 puts operational customers before public marketplace scale-up.

## Commercial gate (§27)
Market/competitor research (eMlimi, SmartMsika, Yanga, Chithumba, Agro Acres, NAMIS…), customer discovery (traders/aggregators first), one realistic pilot with willingness-to-pay evidence — required before broad build. Pricing is to be researched, not invented.

## Unresolved / needs-decision items
See `docs/architecture/UNRESOLVED-QUESTIONS.md`. Nothing below was silently assumed into code in Phase 0 (only health/skeleton built).
