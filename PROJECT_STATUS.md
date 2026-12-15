# UTS AgriFlow — Project Status

**Last updated:** 2026-12-15
**Authoritative architecture:** AGF-ARCH-001 v1.1
**Current phase:** Phase 1 — Platform Foundation (PR-A backend implemented & verified locally; PR-B frontend pending)

## Status summary

| Area | Status | Notes |
|---|---|---|
| Product strategy and architecture | Approved baseline | AGF-ARCH-001 v1.1 |
| Local repository scaffold | Implemented | Phase 0 foundation merged (PR #1, merge commit 990e21a) |
| GitHub organisation repository | Tested and verified | Urodin-Tech-Systems/UTS-AgriFlow PUBLIC/main; gh authenticated as fortunembwana (repo/workflow/read:org) |
| Architecture analysis & ADRs | Implemented | ARCHITECTURE-ANALYSIS.md; docs/adr/0001-0011; UNRESOLVED-QUESTIONS (Q1/Q2/Q3/Q11 closed 2026-12-14) |
| Reproducible development environment | Implemented (local) | Docker Engine 29.10.1 / Compose v5.8.1; PostgreSQL 16 + Redis 7 via Compose healthy. Host port 5432 held by unrelated uts-website-db-1; AgriFlow uses POSTGRES_HOST_PORT=5440 locally |
| CI/CD foundation | Implemented (configured) | .github/workflows/ci.yml: backend owner-migrate + agriflow_app tests with RUN_RLS_TESTS=1 on PostgreSQL; frontend lint/typecheck/test/build; compose-config |
| Domain model and ERD | Implemented (design) | docs/database/DOMAIN-MODEL.md + ERD.md; Phase 1 identity/org subset now coded |
| Market and customer validation | Planned | Required commercial validation gate (Q7 open) |
| Phase 1 identity backend (PR-A) | Tested and verified (local) | Custom UUID user (email USERNAME_FIELD), registration/login/logout/profile, email verification, password reset/change, hashed single-use expiring tokens, console email backend. PG suite as agriflow_app incl. RLS tests; SQLite fallback passes with RLS skipped |
| Organisations, memberships, RBAC (PR-A) | Tested and verified (local) | Organisation CRUD/lifecycle, memberships, hashed invitations, org-scoped roles/permissions, last-owner protection, escalation checks, organisation switching |
| Tenant isolation / RLS (PR-A) | Tested and verified (local) | agriflow_owner (DDL) vs agriflow_app (NOBYPASSRLS runtime); ENABLE+FORCE RLS on 7 tenant tables; transaction-local set_config(..., true); missing context denies; connection-reuse safe |
| Audit logging (PR-A) | Implemented (local) | Append-only AuditEvent (model guard + REVOKE UPDATE/DELETE for agriflow_app); security-sensitive actions recorded without secrets/tokens |
| Proprietary IP / licensing | Implemented | ADR-0011; docs/legal/PROPRIETARY-NOTICE.md; docs/legal/THIRD-PARTY-LICENCES.md. No open-source licence; repository stays PUBLIC |
| API contract (PR-A) | Tested and verified (local) | /api/v1/ URL versioning; drf-spectacular schema generates with 0 errors; Swagger UI at /api/v1/docs/ |
| Phase 1 frontend foundation (PR-B) | Planned | Design tokens (#174B35/#287A50/#D9A52E/#F1D78A/#F5F7F2/#202B24/#738075 + semantic colours), auth screens, organisation selection, workspace shell, same-origin proxy. Next task |
| Business modules (marketplace, procurement, subscriptions, etc.) | Deferred | Deliberately not implemented in Phase 1 PR-A |

## Immediate work

1. Push branch `feat/phase1-identity-tenancy-backend` and open the Phase 1 PR-A pull request; confirm GitHub Actions green. (Branch not yet pushed; no pull request opened.)
2. Phase 1 PR-B frontend foundation — see the [Phase 1 PR-A implementation report](docs/development/PHASE1-PR-A-IMPLEMENTATION-REPORT.md) and the internal continuity handoff (§8) at `docs/development/handoffs/PHASE1-PR-A-CONTINUITY-HANDOFF.md`.
3. Market/customer discovery and pilot validation (commercial gate, section 27) — Q7 remains open.
4. Q4–Q10 and Q12–Q14 remain open per docs/architecture/UNRESOLVED-QUESTIONS.md (storage, payments, pricing, legal, deployment/backup, inventory valuation, offline sync, search).

## Rules for status updates

Use only: Planned, In progress, Implemented, Tested and verified, Blocked, or Deferred. A directory, stub, or documentation heading is not an implemented feature.
