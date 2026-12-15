#!/bin/sh
# Provision owner/runtime roles on first databaseinit (ADR-0004).
# Runs as the bootstrap superuser ($POSTGRES_USER). Dev passwords come
# from env with insecure local defaults — production must set real secrets
# via the deployment secret manager and remove agriflow_app CREATEDB.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<EOSQL
CREATE ROLE agriflow_owner LOGIN PASSWORD '${POSTGRES_OWNER_PASSWORD:-change-me-owner-dev-only}' NOSUPERUSER NOCREATEDB NOBYPASSRLS;
CREATE ROLE agriflow_app LOGIN PASSWORD '${POSTGRES_APP_PASSWORD:-change-me-app-dev-only}' NOSUPERUSER CREATEDB NOBYPASSRLS;
GRANT CONNECT ON DATABASE "$POSTGRES_DB" TO agriflow_owner, agriflow_app;
GRANT CREATE ON SCHEMA public TO agriflow_owner;
ALTER DEFAULT PRIVILEGES FOR ROLE agriflow_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO agriflow_app;
ALTER DEFAULT PRIVILEGES FOR ROLE agriflow_owner IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO agriflow_app;
EOSQL
