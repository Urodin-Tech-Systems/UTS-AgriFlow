# Third-party dependency licences

Recorded 2026-12-15 from installed package metadata and upstream project licence files.
Verify against the upstream licence text at each release before production distribution.
Adding a dependency requires updating this table in the same commit.

## Backend (Python, `apps/backend/requirements*.txt`)
| Component | Version (pinned) | Licence |
|---|---|---|
| Django | 5.2.20 | BSD-3-Clause |
| Django REST Framework | 3.16.1 | BSD-3-Clause |
| drf-spectacular | 0.29.0 | BSD-3-Clause |
| django-cors-headers | 4.9.0 | MIT |
| psycopg (PostgreSQL driver) | 3.3.10 | LGPL-3.0-or-later |
| Celery | 5.5.3 | BSD-3-Clause |
| redis-py | 6.4.0 | MIT |
| Gunicorn | 23.0.0 | MIT |
| pytest (dev) | 8.4.2 | MIT |
| pytest-django (dev) | 4.14.0 | BSD-3-Clause |
| Ruff (dev tool) | 0.17.7 | MIT |

Transitive dependencies inherit their upstream licences via the packages above
(see `pip freeze` / lockfile for the exact set at release time).

## Frontend (Node, `apps/frontend/package.json` + lockfile)
| Component | Licence |
|---|---|
| Next.js, React, React DOM | MIT |
| Tailwind CSS, PostCSS, Autoprefixer | MIT |
| TypeScript | Apache-2.0 |
| ESLint, eslint-config-next, Vitest | MIT |
| @types/node, @types/react, @types/react-dom | MIT |

PostgreSQL (BSD-style PostgreSQL License) and Redis (BSD-3-Clause) are infrastructure
services, not redistributed AgriFlow code. Docker Desktop is a local development tool
and is not part of the product.
