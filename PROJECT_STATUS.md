# UTS AgriFlow — Project Status

**Last updated:** 2026-12-15
**Authoritative architecture:** AGF-ARCH-001 v1.1
**Current phase:** Phase 1 — Platform Foundation (PR-A backend implemented & verified locally; PR-A merged PR #2 db74a96; PR-B implemented, integration in progress)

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
| Phase 1 frontend foundation (PR-B) | Tested and verified (HTTP integration) | Design tokens (#174B35/#287A50/#D9A52E/#F1D78A/#F5F7F2/#202B24/#738075 + semantic colours), auth screens, organisation selection, workspace shell, same-origin proxy. Full-stack HTTP flows verified against merged PR-A 2026-12-15; interactive browser QA outstanding |
| Business modules (marketplace, procurement, subscriptions, etc.) | Deferred | Deliberately not implemented in Phase 1 PR-A |

## Immediate work

1. Push `feat/phase1-frontend-foundation` and open the PR-B pull request (do not merge without review); confirm GitHub Actions green.
2. Phase 1 PR-A implementation report: `docs/development/PHASE1-PR-A-IMPLEMENTATION-REPORT.md`; internal continuity handoff at `docs/development/handoffs/PHASE1-PR-A-CONTINUITY-HANDOFF.md`.
3. Market/customer discovery and pilot validation (commercial gate, section 27) — Q7 remains open.
4. Q4–Q10 and Q12–Q14 remain open per docs/architecture/UNRESOLVED-QUESTIONS.md (storage, payments, pricing, legal, deployment/backup, inventory valuation, offline sync, search).

## Rules for status updates

Use only: Planned, In progress, Implemented, Tested and verified, Blocked, or Deferred. A directory, stub, or documentation heading is not an implemented feature.

## Phase 1 PR-B update (2026-12-15)

| Area | Status | Notes |
|---|---|---|
| Design system and reusable UI components | Implemented; component-tested | `docs/design/DESIGN-SYSTEM.md`; tokens in `apps/frontend/app/globals.css` |
| Authentication experience | Tested and verified (HTTP integration) | Register/verify/login/logout/reset/profile exercised through the proxy against merged PR-A; browser click-through outstanding |
| Organisation experience | Tested and verified (HTTP integration) | Create/list/switch/invite (incl. wrong-account rejection)/roles exercised; backend authorizes every request |
| Same-origin API client and CSRF handling | Tested and verified (HTTP integration) | `/api/v1/` prefix via Next rewrite (note: `API_ORIGIN` is baked at production build time); production reverse proxy required |
| Authenticated workspace shell | Implemented | Responsive navigation; future modules disabled Planned items |
| PR-A backend merge to `main` | Tested and verified | Merged PR #2, merge commit `db74a96`; PR-B rebased onto updated `origin/main` |
| Business modules | Deferred | Out of scope for Phase 1 PR-A/PR-B |

Detailed handoff: `docs/development/handoffs/PHASE1-PR-B-CONTINUITY-HANDOFF.md` (internal; not linked from README).
