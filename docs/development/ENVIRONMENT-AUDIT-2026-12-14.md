# Phase 0 environment & repository audit — 2026-12-14

## Repository / GitHub
- Local: `C:\Users\fortu\UTS\Projects\UTS-AgriFlow`, branch `main` clean at audit start; remote `origin` = `https://github.com/Urodin-Tech-Systems/UTS-AgriFlow.git`.
- GitHub CLI authenticated as **fortunembwana** (keyring), scopes `gist, read:org, repo, workflow`; git protocol https.
- Repo verified via `gh repo view`: `Urodin-Tech-Systems/UTS-AgriFlow`, **PUBLIC**, default branch `main`.
- Sprint renders of the scaffold showed placeholder directories only — no application code existed before this branch.
- Reference repos inspected for conventions only (no code copied): `UTS-OpsPilot` (pyproject/ruff/pytest discipline), `MOVA`, `UTS-Website`, `anek-website` all present locally under `C:\Users\fortu\UTS\Projects\`.

## Local tooling (verified outside the agent sandbox, whose PATH is restricted)
| Tool | Found | Version / note |
|---|---|---|
| Git | Yes | 2.55.0.windows.3 |
| GitHub CLI | Yes | authenticated (above) |
| Python | Yes | 3.13.15 (`...\Python313\python.exe`), pip 26.2.1 |
| Node.js | Yes | v24.19.0; npm 11.17.0 (use `npm.cmd` in PowerShell — execution policy blocks `npm.ps1`) |
| Docker Desktop | **Blocked** | winget lists Docker.DockerDesktop 4.102.0 and `C:\Program Files\Docker\Docker` exists (modified 2026-12-14), but no `docker.exe` on PATH, no `com.docker.service`, no running Docker process at audit time — install appears incomplete. Not reinstalled over the partial install; owner should finish/repair Docker Desktop, then re-run `docker --version`. Compose is therefore validated in CI, not locally. |
| PostgreSQL (host) | No | Use Docker service (above) or CI service; host-only smoke tests fall back to SQLite (documented, RLS not exercised). |
| Redis (host) | No | Use Docker service or CI service. |
| WSL | Blocked in sandbox | `wsl --status` access-denied inside sandbox; irrelevant once Docker Desktop is repaired. |

## Dependency versions checked (2026-12-14 registries)
- PyPI latest seen: Django 6.1.4, DRF 3.18.3. **Pinned line chosen: Django 5.2 LTS + DRF 3.16** — supported LTS, widest ecosystem compatibility (drf-spectacular/celery), lower upgrade risk for a foundation; recorded in ADR-0001 trade-offs. Revisit before Phase 1 build.
- npm latest seen: Next 16.5.1, React 19.3.x, Tailwind 4.3.5, TypeScript 7.0.2. **Pinned line chosen: Next 15.3 + React 19.1 + Tailwind 3.4 + TS 5.8** for the same reason; lockfile (`package-lock.json`) is the exact pin for CI (`npm ci`).
- Python packages are range-pinned in `requirements.txt`/`requirements-dev.txt` and verified by local install + tests on Python 3.13; freeze exact transitive pins before production (Phase 11).

## Blockers carried forward
1. Docker Desktop CLI incomplete locally → `docker compose up` unverified locally; CI `compose-config` job validates syntax, backend job validates against real PostgreSQL/Redis services.
2. Python/Node are used in CI pinned to 3.13 / 22 LTS (Nodefile in CI uses 22; local 24 also works — `engines` floor is >=20.9).
