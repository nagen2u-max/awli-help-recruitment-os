# Validation report

7 September 2026 · AWLI Recruitment OS 0.4.0

## Executed successfully

| Check | Result |
|---|---|
| Automated backend suite | **48 passed** using pytest and FastAPI TestClient |
| Next.js production build | **Passed**: compilation, TypeScript checks, prerendering and standalone build tracing |
| Persistent demo smoke | **Passed**: seed a temporary on-disk SQLite database, dispose/reopen connection, authenticate, retrieve six prospects and expected two high-score leads |
| Running HTTP stack | **29 checks passed**: frontend, BFF session, cookie flags, authenticated students/brief, command filter, persistent task creation/completion, cross-origin denial, unknown-rule refusal, AI-disabled response and sign-out |
| Contract export | **Passed**: SQLAlchemy PostgreSQL DDL generation, OpenAPI, six prompts, strict tools, allowlists and physical ERD |
| Source packaging | Source and documentation only; dependencies, build output, database files and environment secrets excluded |

Backend coverage: tenant and role isolation; score boundaries; invalid/non-finite inputs; unknown evidence; forbidden outcome recording; expired/missing knowledge; shared identifiers; consent/minor gates; priority/task deduplication; attribution and unknown ROI; webhook HMAC/deduplication/STOP; AI-disabled mode; strict tool allowlists; command filtering; CRM replay; public registration notice versions and non-disclosure; queued-send permission withdrawal; exact 24-hour closure; cross-tenant foreign keys; phone versus WhatsApp consent; marketing versus service purpose.

One upstream deprecation warning is emitted for Starlette's use of an AnyIO BlockingPortal alias. It did not fail tests. It should be checked when upgrading those pinned dependencies.

## Not executed in this environment

- Docker container startup, image pull/build and Compose orchestration: Docker and its daemon are unavailable here. A system package installation attempt failed because the execution environment does not permit required user/group operations.
- Real PostgreSQL migration application, runtime-role RLS, database triggers and concurrency: PostgreSQL binaries/server are unavailable here. Compiled DDL is not proof of successful execution.
- Browser/visual/accessibility testing: no browser QA session was requested or run. Frontend compilation, TypeScript checks and actual browser-facing HTTP requests passed; client-side hydration, layout and interactive browser behaviour still need the release QA gate.
- Live OpenAI Responses calls, model-specific evals, Meta delivery/webhook verification through a public HTTPS endpoint and HELP CRM sync: credentials and approved external endpoints were not supplied.
- Metabase dashboards, n8n schedules, load tests, security scanning and backup restore.

## Operationally disabled or incomplete

Live sending and AI default OFF. Autonomous student replies and out-of-window template sending are explicitly blocked. All seed data is synthetic. HELP knowledge is unverified and rule checks fail closed. Public capture requires a configured approved notice before link generation.

Production SSO, row assignment restrictions, source-derived score projections, stable recommendation SLA/cooldowns, contact verification UI, retention/rights execution, atomic handoff, approved templates, actual CRM mapping and operational alerting remain backlog/release gates. Their design in the specification must not be mistaken for a shipped capability.

No live students, school contacts, applications or messages were imported, contacted, approved or transmitted during this build. No infrastructure, messaging or model spend was activated.

## Runtime fixes verified in this continuation

The local launcher preserves virtual-environment executable symlinks, verifies pinned dependencies, stages standalone static assets and runs the API and frontend together. The BFF now accepts mutations only from the configured APP_ORIGIN, fixing standalone sign-in without relaxing cross-origin protection. Both services started successfully in SQLite development mode. The runtime and its token/database/log files are private and excluded from the source archive.

Release 0.3.0 additionally verifies persistent recommendation deadlines/cooldowns, monotonic enrolment state, delayed/tied consent withdrawal, explicit school stages, draft approval reset, identity rechecks and exclusive takeover, unresolved STOP persistence, malformed rule criteria and typed/timezone inputs. See `RELEASE-0.3.0.md`.

Release 0.3.0 verifies event rosters, registration/attendance, school-link updates, cohort counts and explicit event counselling. The full running stack passed 27 HTTP checks and was stopped cleanly by `--verify-only`.


Release 0.4.0 checks staging configuration refusal, readiness with incomplete schemas and fresh-bootstrap reference ordering. 48 automated tests and 29 live HTTP checks passed; Next.js production compilation and types passed. PostgreSQL bootstrap ordering was corrected in a new `001_bootstrap.sql`; legacy `001_initial.sql` remains unchanged. PostgreSQL execution and the newly packaged CI/container checks have not run here. No hosted deployment occurred.
