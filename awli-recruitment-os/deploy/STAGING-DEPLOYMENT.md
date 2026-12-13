# AWLI × HELP: private staging deployment

Release 0.4.0 · Pilot: **Sri Bestari Private School**.

## Deployment boundary

This release prepares a private staging service with synthetic data. It does not approve real student-data ingestion or public production access. No server has been provisioned, no domain changed and no paid service activated. The application rejects `AWLI_ENV=production` because SSO, assignment-level access and operational retention/rights workflows are still incomplete. An environment flag cannot establish HELP approval.

Use one approved Linux host with Docker Engine/Compose and a private HTTPS access gateway. The database, API and frontend remain behind that gateway; host port bindings are loopback only. Keep access restricted to named testers. Do not expose the API port or Docker socket. Hosting provider, region, access gateway and domain must be selected by the deployment owner before execution. No provider or budget has been assumed.

## What changed

- Corrected the fresh PostgreSQL bootstrap order: create `tenants` before tenant foreign keys. Use **001_bootstrap.sql** for a fresh database. **001_initial.sql is preserved for history and must not be used for fresh installs.** Logical migration versions remain 1 and 2.
- Added `/live` for process liveness and `/ready` for configuration, complete table set, migration version and PostgreSQL runtime-role/RLS checks. Neither is proof that business workflows or external providers work. Public readiness failures return no database details.
- Compose now passes an explicit application environment instead of sharing every variable from the environment file. The API no longer receives the database owner password.
- Added a staging overlay with secure cookies, disabled external sends/AI, read-only application filesystems, temporary writable caches, reduced container privileges and memory/process limits.
- Added private staging environment generation, a read-only deployment preflight, a serial forward-migration runner, a PostgreSQL integration command and a CI workflow. CI is packaged, not executed remotely or connected to a repository.

## First installation on the approved host

Extract the source package and install Docker/Compose, Python 3.12+ and Node.js 22+ through the host's approved administration process. The commands below use Docker for application dependencies. Run from the project root.

Generate configuration using the actual gateway origin (replace the example):

```bash
python3 scripts/init_env.py --mode staging --origin https://awli-staging.example.org
```

This creates a private `.env.staging` without overwriting an existing file. Keep it outside shared archives and repositories. It contains generated credentials. Do not print resolved Compose configuration into tickets or logs because interpolation can reveal credentials.

Start the database first and confirm that its initialisation succeeds:

```bash
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml up -d db
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml exec -T db psql -U awli_owner -d awli -c 'SELECT version FROM schema_migrations ORDER BY version;'
```

Expect versions 1 and 2. A failed initialisation can leave a volume that will not rerun Docker init scripts. Preserve evidence and inspect it; do not delete an existing data volume to force a retry. Repair/recreate only a confirmed disposable staging database through its owner.

Build and start the application:

```bash
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml up --build -d api web
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml exec -T api python scripts/deployment_preflight.py --database
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml exec -T api python -m app.bootstrap seed
```

A healthy API verifies the migration state and a non-owner, non-superuser, non-BYPASSRLS role. Seed is explicit and synthetic only. No real school contacts or students are imported. Container startup sequencing uses readiness health checks; Compose waits for a dependency marked `service_healthy`. [Docker startup-order documentation](https://docs.docker.com/compose/how-tos/startup-order/).

Configure the approved HTTPS access gateway to forward to host loopback port 3000, preserving the public origin. Test HTTPS/certificate validation, access denial for an unauthorised tester and secure cookie behaviour. Do not use a public anonymous tunnel. Staff tokens currently last one hour; generate and distribute them privately only to named staging testers. A public live-student QR flow is outside this private staging release; staging capture demonstrations must remain synthetic and gateway-protected.

## PostgreSQL verification before accepting staging

On a **disposable PostgreSQL 16+ test service** with pgvector available, install backend requirements into a private Python virtual environment. Supply `AWLI_TEST_POSTGRES_ADMIN_URL` privately through the host secret mechanism and run:

```bash
python scripts/verify_postgres.py
```

The command creates a randomly named test database and restricted test role, applies migrations and checks RLS isolation, cross-tenant write denial and the audit mutation trigger. It removes only that generated database/role afterwards. It requires database/role creation privileges on that test service. Do not point it at a production administrative endpoint. These are focused checks, not a concurrency, performance or full security certification. The included CI workflow runs the same command and builds both Docker images when installed into an approved repository.

## Existing database upgrade

Take a backup and confirm its restore before changing schema. Never replay version 1 on a nonempty schema. `scripts/migrate.py` uses `MIGRATION_DATABASE_URL` supplied privately, serialises migration execution with an advisory lock, verifies known contiguous history and applies missing versions only. Keep owner credentials out of the running API. A database already at versions 1 and 2 needs no new domain migration for 0.4.0.

Docker init scripts run on an empty data directory only. Upgrading existing volumes requires the owner migration procedure; `docker compose up` alone does not apply missing migrations.

## Backup and rollback rehearsal

Use an approved encrypted backup destination and restrict access; the dump command alone does not encrypt files. Example from the host, after creating and securing the destination:

```bash
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml exec -T db pg_dump -U awli_owner -d awli -Fc > /approved-encrypted-backup/awli-staging.dump
```

Check the process exit status and file before accepting the backup. Do not back up using the tenant-restricted application role: `pg_dump` normally disables row security and fails if its role cannot bypass it. [PostgreSQL pg_dump documentation](https://www.postgresql.org/docs/current/app-pgdump.html).

Rehearse restoring into a separate disposable PostgreSQL instance with pgvector and compatible owner/runtime roles, never over the active database. Verify migration history, tenant-scoped record counts, RLS denial and a representative student/event workflow. Keep role provisioning and configuration separately recoverable: database dumps do not include cluster-global roles. [PostgreSQL pg_dumpall documentation](https://www.postgresql.org/docs/current/app-pg-dumpall.html).

Application rollback means redeploying the previously retained compatible image after a failed canary. Do not drop columns/tables or blindly reverse migrations. Take another protected backup and reconcile any writes before considering restoration. Image scanning, approved immutable digests and a successful restore rehearsal are required release evidence; mutable image/action tags in this package still need pinning in the approved release pipeline.

## Acceptance evidence

Record: approved host/region/domain; named tester access; successful PostgreSQL suite; actual Compose startup and readiness; gateway/TLS and secure-cookie checks; browser Student/School 360, event registration/attendance/counselling and opt-out tests; encrypted backup and restored canary; no external messages; named rollback/incident owner.

Local checks verify SQLite/API behaviour and frontend compilation. Docker, PostgreSQL execution and browser/gateway validation are still **not executed in this workspace**. The next deployment decision is the approved hosting server and staging domain. HELP policy, real-data access, production activation and financial commitments require their designated owners.
