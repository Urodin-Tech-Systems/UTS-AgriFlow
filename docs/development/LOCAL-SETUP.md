# Local development setup

## Prerequisites
Git, Python 3.13, Node 22+ (`npm.cmd` on Windows PowerShell), Docker Desktop (for PostgreSQL/Redis via Compose — see audit doc if CLI missing).

## 1. Environment
Copy `.env.example` to `.env` (Compose) — placeholders only, synthetic data only.

## 2. Infrastructure (PostgreSQL + Redis)
```bash
docker compose up -d db redis
docker compose ps   # wait for healthy
# If host port 5432 is taken on this machine (unrelated uts-website-db-1),
# start PostgreSQL on an alternate host port instead:
#   $env:POSTGRES_HOST_PORT="5440"   # PowerShell
#   export POSTGRES_HOST_PORT=5440   # bash
# The container still listens on 5432 internally; only the host mapping changes.
# First init also provisions DB roles agriflow_owner (migrations/DDL) and
# agriflow_app (runtime, NOBYPASSRLS) - see infrastructure/docker/postgres/init-roles.sh
# and ADR-0004. Dev passwords come from POSTGRES_OWNER_PASSWORD /
# POSTGRES_APP_PASSWORD (see .env.example); never use them outside local dev.
```
Without Docker (host-only smoke): backend falls back to SQLite and Celery eager mode — RLS/PostgreSQL behaviour is then NOT exercised; CI always runs PostgreSQL.

## 3. Backend
```bash
cd apps/backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |  macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate          # run as agriflow_owner (see roles above)
python manage.py runserver          # http://localhost:8000/health/ , /api/v1/docs/
pytest -q                            # tests (SQLite fallback or POSTGRES_* env)
ruff check .
```
With Compose DB (host perspective): set `POSTGRES_HOST=localhost POSTGRES_PORT=<POSTGRES_HOST_PORT, default 5432> POSTGRES_DB=agriflow POSTGRES_USER=agriflow_owner POSTGRES_PASSWORD=<owner password from .env>` for migrations, and `POSTGRES_USER=agriflow_app` + `RUN_RLS_TESTS=1` for the PostgreSQL test run. Inside Compose the hostname is `db`. RLS security tests (tests/security/test_rls.py) FAIL on SQLite when RUN_RLS_TESTS=1, and must run as agriflow_app (never superuser/owner).

## 4. Frontend
```bash
cd apps/frontend
npm ci
npm run dev                          # http://localhost:3000
npm run lint && npm run typecheck && npm run test && npm run build
```

Frontend API requests are same-origin (`/api/v1/...`). In development, Next.js rewrites proxy them to Django at `API_ORIGIN` (default `http://localhost:8000`), so start the backend first for authentication and organisation flows. To use a different backend origin: `$env:API_ORIGIN = "http://localhost:8000"` (PowerShell) before `npm run dev`. Production deployments must place a reverse proxy in front so the frontend and `/api/v1/` share one origin; see `docs/design/DESIGN-SYSTEM.md`.

## 5. Full stack via Compose (profile `app`)
```bash
docker compose --profile app up --build
```

## Troubleshooting
- PowerShell `npm.ps1 cannot be loaded` → use `npm.cmd`.
- `python` not found → use full Python 3.13 path/py launcher with 3.13, ensure Scripts dir on PATH.
- Docker CLI missing though Desktop installed → repair/reinstall Docker Desktop, restart, re-check `docker --version`.
- Tenant/RLS tests require PostgreSQL (Compose or CI) — SQLite runs will not validate RLS.
