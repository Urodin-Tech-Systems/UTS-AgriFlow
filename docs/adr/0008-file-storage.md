# ADR-0008 File storage (S3-compatible)
- Status: **Accepted direction** (§3.3); provider **Open** (Q4) · Date: 2026-12-14
## Decision
Private buckets, organisation-prefixed keys, DB `FileObject` registry, authorised short-lived signed downloads; validate type/size, AV-scan hook placeholder before production uploads. No public object URLs for tenant records.
