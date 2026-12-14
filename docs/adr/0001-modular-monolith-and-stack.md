# ADR-0001 Modular monolith & approved stack
- Status: **Accepted** (AGF-ARCH-001 §33) · Date: 2026-12-14
## Context/Problem
Central SaaS for Malawi→regional growth; low infra cost, small team, strong consistency for money/stock.
## Options
(1) Modular monolith (chosen), (2) microservices now, (3) separate marketplace+ops apps.
## Decision
Single deployable Django modular monolith, shared PostgreSQL, API-first; modules = Django apps with explicit service boundaries/domain events. Stack per §3.3. Foundation pins: Django 5.2 LTS/DRF 3.16 (supported LTS vs newest Django 6.1 at audit), Next 15/React 19/Tailwind 3.4/TS 5.8, Python 3.13, Node 22 CI. Revisit majors at Phase 1 start with compatibility evidence.
## Consequences
Microservice extraction only via future ADR with demonstrated need. Module coupling controlled by app boundaries + no cross-app ORM joins without service interfaces.
