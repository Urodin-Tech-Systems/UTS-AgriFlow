# ADR-0010 Deployment, environments & backup
- Status: **Accepted direction** (§24–25, §33); provider/RPO **Open** (Q10) · Date: 2026-12-14
## Decision
Docker-based central SaaS; dev/staging/production separation; versioned images, migration-on-deploy with rollback notes, health checks; automated PostgreSQL backups + **restoration drills** before production (Phase 11 gate); secrets via environment/secret manager, never Git. Dedicated/hybrid/on-premises remain future options requiring separate design.
