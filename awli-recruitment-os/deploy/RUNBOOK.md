# Operations runbook

Read `STAGING-DEPLOYMENT.md` for the concrete 0.4.0 installation and release boundaries. Fresh installations use `001_bootstrap.sql`; the original `001_initial.sql` is historical and has a table-order defect.

## Preflight

Confirm approved environment and data boundary. Build both containers; run critical-path and PostgreSQL suites; apply migration as owner; verify runtime is not owner/superuser/BYPASSRLS. Enable encrypted backups, TLS and secure cookies. Set APP_ORIGIN to the exact HTTPS frontend origin so the BFF can enforce same-origin mutations behind the deployment proxy. Do not seed synthetic data into a real-data tenant.

The initial Compose images are reproducible version tags, but are not immutable image digests. Resolve and scan approved digests in release CI. The current environment did not provide Docker/PostgreSQL, so validate all container startup and migration paths before accepting a release.

## Database release

Back up and rehearse restore. Apply forward migration with separate owner credentials. Read `schema_migrations`; never rerun the baseline on a nonempty database. Deploy compatible API then frontend. The `/ready` probe checks schema, migration version and runtime-role isolation, not business-level readiness; run an authenticated tenant-scoped canary and a denied cross-tenant canary.

## Model outage

Disable AI_ENABLED or leave it unconfigured. Deterministic brief, scoring, rules and tasks remain available. No model result is needed to record an application or respect opt-out. Provider errors show a service-unavailable state; do not retry unboundedly.

## Messaging incident

Set WHATSAPP_SEND_ENABLED=false and stop the scheduled worker. Preserve inbound webhook processing and handoff tasks if safe. Inspect outbox RECONCILE/SENDING rows against provider records using a restricted operator. Never reset them to PENDING without proving no message was sent. Check current consent, owner and window before any approved retry. A duplicated incoming provider message must not create a repeated task.

## Privacy incident

Restrict affected access, preserve minimised evidence, notify the designated HELP/Awli privacy owner and follow their approved breach plan. The app does not decide whether or when regulatory notification is legally required. Do not forward student transcripts to general incident channels. Record actions without duplicating exposed personal content.

## Knowledge incident

An authorised verifier retires the affected version. Until a valid corrected version is published, related rule checks must return UNKNOWN. Review drafts prepared from the retired source before they can be approved. The current draft model does not persist knowledge dependencies, so the pilot owner must do this review manually; add dependency-aware invalidation before scale.

## Access rotation

Sandbox AUTH_SECRET rotation invalidates existing staff and capture tokens; distribute replacement short-lived tokens through an approved channel. Production requires IdP membership revocation and signing-key rotation. Never put tokens in source control, telemetry or shared screenshots.

## Go-live hold points

Do not activate live messaging or ingest real students until SSO/access scope, capture abuse protection, retention/rights operations, approved privacy notice, HELP knowledge ownership, integration tests and named incident responders are complete. Approval is for the concrete release and deployment audience, not a blank authorisation for future actions.
