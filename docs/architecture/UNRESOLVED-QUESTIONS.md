# Unresolved questions & decisions needing approval

Phase 0 records these rather than inventing answers (AGENTS.md). Status: **Open** until owner/ADR approval.

**Closed 2026-12-14 (owner-approved):** Q1 (Django sessions, HttpOnly+CSRF, OIDC-ready — ADR-0003/0005), Q2 (transaction-local `set_config`, owner/app roles, FORCE RLS — ADR-0004), Q3 (URL `/api/v1/` + OpenAPI — ADR-0006), Q11 (proprietary, no OSS licence, repo stays public — ADR-0011). Rows below retained for history; Q4–Q10/Q12–Q14 remain open.

| # | Question | Why it matters | Phase gate |
|---|---|---|---|
| Q1 | Auth mechanism: Django sessions+DRF SessionAuth (foundation default in code) vs JWT/OIDC? MFA provider? | §4.1/§20.1 require secure short-lived credentials, revocation, optional MFA | Phase 1 ADR-0005 approval |
| Q2 | RLS mechanics: `SET LOCAL app.tenant_id` per transaction via middleware + `current_setting()` policies? Bypass role for migrations/platform admin? pgbouncer mode? | §3.7 pooling leak risk | Phase 1 ADR-0004 approval |
| Q3 | API versioning: `/api/v1/` prefix (skeleton) vs header/media-type? | §16 integrations | Phase 1 ADR-0006 |
| Q4 | Object storage provider/bucket + signed-URL policy (S3-compatible, provider TBD)? | §3.3 file storage | Phase 1/6 ADR-0008 |
| Q5 | Payment channels: record-only initially (§11.4); Airtel Money/TNM/bank validation owner + contracts? | No unvalidated payment integration | Phase 8 |
| Q6 | Pricing/plans (§17): researched prices, limits, transaction-fee rules? | Commercial model | Phase 0 market validation / Phase 2 |
| Q7 | Pilot customer + willingness-to-pay evidence (§27.4)? | Gate before broad build | Phase 0 gate |
| Q8 | Competitor research findings (eMlimi etc.) — confirmed vs advertised functionality | Positioning | Phase 0 |
| Q9 | Legal: Malawi Data Protection Act, e-transactions, tax/invoicing, warehouse receipts (§20.6) | Release-blocking compliance | Before production claims |
| Q10 | Deployment target + backup/DR (§24): provider, regions, RPO/RTO, who operates? | Cost + reliability | Phase 11 |
| Q11 | Repository licence (none present; public repo defaults to all-rights-reserved) | Legal clarity for contributors | Owner decision |
| Q12 | Inventory valuation (weighted-average candidate §9.6) + grading standards per commodity (§8.4) | Finance correctness | Phases 5–6 |
| Q13 | Offline client storage/sync protocol details (§14): IndexedDB schema, mutation queue, conflict UX | Phase 10 design | Phase 10 ADR-0009 detail |
| Q14 | Search: PostgreSQL FTS sufficient at pilot scale? (§15) | Avoid premature infra | Revisit at scale metrics |
