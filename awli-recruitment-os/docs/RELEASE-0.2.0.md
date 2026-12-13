# AWLI × HELP Recruitment OS 0.2.0

7 September 2026. Runnable development release; production deployment remains gated.

## Fixed

- Recommendation deadlines persist across refreshes. Accepting the same recommendation returns the same task. Completing or cancelling it pauses that unchanged recommendation for seven days; changed action/signals can generate new work. Cooldown is currently fixed in code, not a HELP policy decision.
- Late offers and additional applications cannot move enrolled students backwards in the funnel.
- Delayed registration review preserves original consent timestamps and cannot override a newer withdrawal. Equal-time withdrawals win. QR service permission covers WhatsApp, not phone calls. A minor registration conservatively restores minor safeguards on the resolved identity.
- Sending rechecks verified, nonshared recipient identity, consent, human ownership, the approving owner and the 24-hour window. Future inbound timestamps do not open a send window.
- STOP persists on unresolved conversations. Later identity resolution cannot silently reopen them. No opt-in restoration workflow is implemented yet.
- Recruiters cannot steal owned conversations. Verified identity review can unlock a held conversation for its authorised owner.
- Editing a message clears its approval. Queued drafts are immutable. Repeated queue requests return the existing outbox record. Live workers require PostgreSQL locking and record successful outbound messages in conversation history.
- Malformed rule criteria and incompatible fact types fail closed. Boolean values cannot count as numeric scoring evidence. API dates require time zones; event creation converts local input to an ISO timestamp.
- School engagement requires evidence and does not automatically advance the relationship stage.
- Stale list/detail fetches are discarded after navigation or subsequent selection. This is not a full browser concurrency or accessibility certification.

## Added recruiter workflows

Student counselling-profile editing; channel-specific consent recording; identity attachment and manager review; guardian-evidence verification; explicit school engagement; missing-document editing; conversation reply drafting; message draft editing/approval/queueing; and registration identity review. All mutations retain backend role checks and audit records. Registration review uses an explicit existing student ID or creates a new student after duplicate checks; a richer candidate-picker remains future work.

The event participants API now returns the linked student names. School-enrolment commands use attribution rankings. The automatic launcher adds `--verify-only` to start, verify and stop both services.

## Upgrade

Back up the target database. Keep `migrations/001_initial.sql` unchanged. For an existing PostgreSQL deployment, apply `migrations/002_recommendation_states.sql` once using the migration owner, then deploy the updated application. Check `schema_migrations` first; do not replay an already applied migration. Existing Docker volumes do not rerun init scripts. Fresh Compose databases load both schema files and then runtime roles. This migration grants runtime access when that role already exists and enforces tenant RLS on recommendation state.

SQLite development startup creates the new recommendation table automatically. Existing tasks from 0.1.0 are preserved and are not automatically linked to new recommendation states. Review those tasks before accepting new recommendations to avoid duplicate legacy work.

## Verification and limits

43 automated tests passed; 22 real HTTP stack checks passed; Next.js production build and TypeScript validation passed. Python dependency consistency passed. The test stack uses synthetic data and SQLite. Servers were stopped cleanly after verification; this release is not a persistent hosted site.

PostgreSQL migration execution/RLS/concurrency, Docker deployment, browser interaction/accessibility, live OpenAI, Meta delivery, HELP CRM integration, SSO, operational retention/rights workflows and real HELP knowledge verification remain unvalidated or incomplete. New safety behaviour has regression coverage, but this release does not establish that every bug has been found.

No external messages were sent. School masterlist data remains in the separate review package; its owner conflicts were not resolved or imported here. HELP policies, approved notices, credentials and production approval still need the designated owners.
