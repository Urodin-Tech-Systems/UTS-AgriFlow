# ADR-0007 Background processing (Celery + Redis)
- Status: **Accepted** (§3.3) · Date: 2026-12-14
## Decision
Celery workers for notifications, reporting exports, sync processing, reminders; Redis broker/backend; `CELERY_TASK_ALWAYS_EAGER` only in tests/local. Every tenant task carries explicit `organisation_id` + actor and establishes RLS context (ADR-0004); tasks are idempotent; failures dead-letter via monitoring/alerting (Phase 11 detail).
