# ADR-0009 Offline synchronisation
- Status: **Accepted principles** (§14); protocol detail **Proposed** for Phase 10 (Q13) · Date: 2026-12-14
## Decision
PWA + local storage; mutation queue with client-generated UUIDs; server `SyncMutation` idempotency (unique org+client id), server-authoritative validation (permissions, entitlement, current business state); results per mutation (accepted/rejected/conflict); conflicts surfaced for explicit resolution — never auto-overwrite commercial records. Sensitive ops excluded from offline guarantee.
