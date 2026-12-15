# ADR-0011 Proprietary IP policy & design identity
- Status: **Accepted** (owner decision 2026-12-14) · Date: 2026-12-15
## Decision
UTS AgriFlow is proprietary commercial intellectual property of Urodin Tech Systems. No open-source licence (MIT/Apache/GPL/BSD or otherwise) is granted over AgriFlow code; public GitHub visibility is for portfolio presentation only and does not imply open-source rights. Third-party components keep their own licences (recorded in `docs/legal/THIRD-PARTY-LICENCES.md`); no third-party code may be copied without licence-compatibility verification. Future open-source release of selected components requires separate explicit approval.
## Design identity
Platform tokens are binding: Primary forest `#174B35`, Field green `#287A50`, Harvest gold `#D9A52E`, Maize `#F1D78A`, Natural background `#F5F7F2`, Surface `#FFFFFF`, Primary text `#202B24`, Muted text `#738075`, plus semantic success/warning/danger/info colours with accessible contrast. Implemented in PR-B (frontend foundation); backend PR-A records the decision only.
## Consequences
`docs/legal/PROPRIETARY-NOTICE.md` is the canonical notice. Dependency additions require a licence-record update.
