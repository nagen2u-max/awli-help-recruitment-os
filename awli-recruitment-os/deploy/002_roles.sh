#!/usr/bin/env bash
set -euo pipefail
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=app_password="$APP_DB_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE awli_app LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS', :'app_password') \gexec
GRANT CONNECT ON DATABASE awli TO awli_app;
GRANT USAGE ON SCHEMA public TO awli_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO awli_app;
REVOKE UPDATE, DELETE ON audit_logs, agent_traces, schema_migrations FROM awli_app;
REVOKE INSERT ON schema_migrations FROM awli_app;
SQL
