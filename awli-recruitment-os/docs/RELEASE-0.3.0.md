# AWLI × HELP Recruitment OS 0.3.0

7 September 2026. Event recruitment workflow increment, building on 0.2.0.

## Staff workflow

Open **Events & funnels**, select an event and use its recruitment panel:

1. Record a school's invitation, confirmation, participation or decline, with evidence. This records an existing action; it sends no message.
2. Generate a seven-day registration link once the approved privacy notice is configured. The link opens the existing public registration form. A built-in printable QR image is still pending.
3. Find an existing student by name and register them, or review new public submissions in **Registration review**.
4. Mark or correct attendance from the participant roster.
5. Record a completed event follow-up or counselling session with evidence.
6. Review the event funnel and the students still awaiting explicitly recorded follow-up. Applications and official outcomes continue through their existing permission-controlled workflows.

## Measurement rules

The event funnel reports unique students registered, attended, followed up, counselled, with applications, with recorded offers and enrolled. Multiple applications or repeated counselling records do not duplicate a student in these counts. Applications created before event registration are excluded. Capture review preserves the original registration timestamp for new participation records.

These are observed cohort counts, not causal attribution or proof that an event generated an enrolment. The existing Attribution dashboard retains its separate first-touch/assisted methodology and financial-value requirements. Offers and enrolments are independently recorded; an enrolment does not fabricate a missing offer record.

The Law Olympiad command now checks event-linked follow-up/counselling records. Completing an unrelated task no longer hides a participant. A student with multiple Law Olympiad registrations remains in the result until each relevant event has recorded follow-up.

## API additions

- `GET /events/{id}`: event, school links and observed recruitment funnel.
- `POST /events/{id}/schools`: upsert an evidence-backed school status.
- `POST /events/{id}/followups`: record completed follow-up or counselling for an existing participant.
- `GET /events/{id}/participants`: named participant roster (introduced in 0.2.0, now connected to the screen).

All endpoints are tenant scoped. Writes require a recruiter, manager or administrator; cohort reading uses the existing staff permission set. Evidence is audited. No new database migration beyond 002 is needed.

## Validation and remaining gates

45 automated tests pass, including cohort deduplication, exclusion of earlier applications, event-specific follow-up, school-status updates, cross-tenant denial and write-role checks. Next.js production build and TypeScript checks pass. 27 running HTTP checks passed, including the new event/attendance/counselling/funnel flow. Both services stopped cleanly after verification.

This is a development release using synthetic data and SQLite. No browser interaction/accessibility test, PostgreSQL deployment/concurrency test or live external integration was performed. Production SSO, retention/rights operations, verified HELP knowledge, approved notice, provider configuration and deployment approval remain gates. Real school masterlist data has not been imported.
