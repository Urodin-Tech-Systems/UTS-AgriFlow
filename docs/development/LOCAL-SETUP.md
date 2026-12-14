# Local development setup

## Prerequisites
Git, Python 3.13, Node 22+ (`npm.cmd` on Windows PowerShell), Docker Desktop (for PostgreSQL/Redis via Compose — see audit doc if CLI missing).

## 1. Environment
Copy `.env.example` to `.env` (Compose) — placeholders only, synthetic data only.

## 2. Infrastructure (PostgreSQL + Redis)
```bash
docker compose up -d db redis
docker compose ps   # wait for healthy
```
Without Docker (host-only smoke): backend falls back to SQLite and Celery eager mode — RLS/PostgreSQL behaviour is then NOT exercised; CI always runs PostgreSQL.

## 3. Backend
```bash
cd apps/backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |  macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py runserver          # http://localhost:8000/health/ , /api/docs/
pytest -q                            # tests (SQLite fallback or POSTGRES_* env)
ruff check .
```
With Compose DB: set `POSTGRES_HOST=localhost POSTGRES_PORT=5432 POSTGRES_DB=agriflow POSTGRES_USER=agriflow POSTGRES_PASSWORD=<from .env>` (host perspective; inside Compose the hostname is `db`).

## 4. Frontend
```bash
cd apps/frontend
npm ci
npm run dev                          # http://localhost:3000
npm run lint && npm run typecheck && npm run test && npm run build
```

## 5. Full stack via Compose (profile `app`)
```bash
docker compose --profile app up --build
```

## Troubleshooting
- PowerShell `npm.ps1 cannot be loaded` → use `npm.cmd`.
- `python` not found → use full Python 3.13 path/py launcher with 3.13, ensure Scripts dir on PATH.
- Docker CLI missing though Desktop installed → repair/reinstall Docker Desktop, restart, re-check `docker --version`.
- Tenant/RLS tests require PostgreSQL (Compose or CI) — SQLite runs will not validate RLS.
