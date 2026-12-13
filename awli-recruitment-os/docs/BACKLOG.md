# Developer backlog

P0 blocks a controlled live pilot; P1 enables the five-school operating model; P2 supports broader scale. Implemented means code exists, not that external acceptance has passed.

## Access and tenancy

### SEC-01 · P0 · Implemented; PostgreSQL gate pending

As an administrator, I need institution-scoped access so one university cannot see another university’s records.

**Acceptance:** JWT issuer/audience/expiry checked; absent tenant denied; real PostgreSQL SELECT and mutation attempts across tenants fail.

**Owner:** Platform engineer. **Week:** 1–2. **Dependencies:** None.

### SEC-02 · P0 · Pending

As HELP IT, I need SSO and membership revocation so access follows employment and assignment.

**Acceptance:** Approved IdP integration; MFA policy; revoked membership denied; assignment-restricted recruiter cannot read another owner’s restricted record.

**Owner:** Platform engineer. **Week:** 2. **Dependencies:** HELP IdP and policy.

## Deployment

### SEC-03 · P0 · Packaged; container gate pending

As an operator, I need reproducible private deployment and recovery.

**Acceptance:** Clean Compose startup succeeds; migration owner separated; TLS and secure cookies; backup restores student, consent and audit records within approved RTO.

**Owner:** Platform engineer. **Week:** 2. **Dependencies:** Approved infrastructure.

## Identity

### ID-01 · P0 · Implemented

As a recruiter, I need one canonical record per prospect without merging siblings.

**Acceptance:** Verified exact nonshared identifiers match; shared/unverified identifiers enter review; same name alone never merges; public lookup discloses no record.

**Owner:** Backend engineer. **Week:** 2. **Dependencies:** SEC-01.

### ID-02 · P0 · Pending

As an event recruiter, I need verified contact ownership and a usable review queue.

**Acceptance:** Review UI links pending capture to explicit canonical student with evidence; OTP proof or approved human verification; concurrent submissions produce one reviewed outcome.

**Owner:** Backend engineer. **Week:** 2–3. **Dependencies:** ID-01, provider approval.

### ID-03 · P1 · Pending

As a manager, I need reversible duplicate resolution with retained provenance.

**Acceptance:** Survivor UUID keeps aliases; all child relations reassigned in one transaction; consent never widened; preview and undo tested.

**Owner:** Backend engineer. **Week:** 5. **Dependencies:** ID-02.

## Student 360

### STU-01 · P0 · Implemented

As a recruiter, I need student profile, scores and next actions in one place.

**Acceptance:** Create/search/detail persist after restart; qualification/interest/intake shown; score evidence and consent visible; unknown values remain unknown.

**Owner:** Full-stack engineer. **Week:** 2. **Dependencies:** SEC-01.

### STU-02 · P0 · Pending

As a counsellor, I need structured counselling notes, fact review and assignment.

**Acceptance:** Typed facts carry source/verification timestamp; proposed AI facts require human acceptance; owner changes audited; no identity document in free text.

**Owner:** Full-stack engineer. **Week:** 3–5. **Dependencies:** STU-01.

## School 360

### SCH-01 · P0 · Implemented basic lifecycle

As a school owner, I need a shared relationship record and next engagement.

**Acceptance:** School lifecycle and score visible; engagement advances deliberately and audits actor/time; unknown school details are labelled.

**Owner:** Full-stack engineer. **Week:** 2. **Dependencies:** SEC-01.

### SCH-02 · P0 · Pending

As Nagen, I need verified counsellor contacts and relationship history before outreach.

**Acceptance:** Contact role/source/verification date captured; duplicate contacts reviewed; historical students/leads/outcomes derived from approved records.

**Owner:** Full-stack engineer. **Week:** 3–5. **Dependencies:** Verified Sri Bestari Private School entity.

## Verified knowledge

### KB-01 · P0 · Implemented engine; source pending

As a HELP verifier, I need effective versioned requirements that AI cannot override.

**Acceptance:** Expired/draft/synthetic source rejected; current version cited; overlap rejected; signed-off golden cases pass.

**Owner:** Admissions owner. **Week:** 3. **Dependencies:** Approved HELP documents.

### KB-02 · P0 · Pending

As an admissions reviewer, I need subject-specific and exception rules represented exactly.

**Acceptance:** Approved DSL supports actual HELP qualifications and grade equivalence; missing fact yields UNKNOWN; no unsupported prose treated as rule.

**Owner:** Backend engineer. **Week:** 3. **Dependencies:** KB-01.

### KB-03 · P1 · Pending

As a counsellor, I need source-located semantic retrieval without stale information.

**Acceptance:** Chunk hashes/page locators retained; tenant/status/date filters precede vector ranking; exact rules dominate semantic matches; citation precision eval passes.

**Owner:** Backend engineer. **Week:** 8–9. **Dependencies:** KB-01, approved documents.

### KB-04 · P0 · Pending

As a verifier, I need concurrent publication to be safe.

**Acceptance:** Database exclusion/version constraints reject simultaneous overlapping publication; immutable content edits create new version; retirement audited.

**Owner:** Backend engineer. **Week:** 3. **Dependencies:** KB-01.

## Scoring

### SCO-01 · P0 · Implemented

As a manager, I need explainable configurable lead and school scores.

**Acceptance:** Weights sum to 100; all dimensions required; invalid values denied; coverage and rule version returned; AI cannot change weights or values.

**Owner:** Backend engineer. **Week:** 4. **Dependencies:** STU-01, SCH-01.

### SCO-02 · P0 · Pending

As a manager, I need scores derived from documented evidence instead of manual estimates.

**Acceptance:** Versioned projections from participation/application/knowledge facts; timestamps/decay defined; replay gives same score; unknown never inferred.

**Owner:** Backend engineer. **Week:** 4. **Dependencies:** SCO-01, approved calibration.

## Next best action

### NBA-01 · P0 · Implemented basic engine

As a recruiter, I need actions prioritised by blockers and intent.

**Acceptance:** Suppression wins; permissions reviewed internally; missing documents outrank generic nurture; action includes reason, priority, deadline, confidence and signals.

**Owner:** Backend engineer. **Week:** 4. **Dependencies:** SCO-01.

### NBA-02 · P0 · Pending

As a recruiter, I need stable deadlines and no repeated completed recommendations.

**Acceptance:** Persist first-detected time; business-hours SLA; snooze/dismiss with reason; completed task cooldown; idempotent recommendation version.

**Owner:** Backend engineer. **Week:** 4–5. **Dependencies:** NBA-01.

### NBA-03 · P1 · Pending

As a manager, I need campaign and event opportunities in the same queue.

**Acceptance:** Unfollowed attendee, nurture due and low-registration rules produce ranked recommendations with dedupe/cooldown and consent gates.

**Owner:** Backend engineer. **Week:** 7. **Dependencies:** NBA-02, EVT-01, CAM-01.

## Command centre

### BRF-01 · P0 · Implemented deterministic brief

As a recruiter, I need an actionable morning brief.

**Acceptance:** Live counts reconcile to scoped records; award interest not labelled eligibility; accepting priority creates one task; errors visible.

**Owner:** Full-stack engineer. **Week:** 5. **Dependencies:** NBA-01.

### BRF-02 · P1 · Pending

As a manager, I need a scheduled brief with cited AI commentary.

**Acceptance:** 08:00 Malaysia schedule uses service identity; stored brief survives provider outage; generated commentary cites deterministic totals; no automatic external delivery.

**Owner:** Backend engineer. **Week:** 5. **Dependencies:** BRF-01, approved scheduler.

## Agents

### AGT-01 · P0 · Implemented; live eval pending

As a recruiter, I need a director that delegates through safe tools.

**Acceptance:** Five specialist allowlists; strict args; max 8 model calls; no SQL/send/approval tool; student summaries minimised and AI consent checked.

**Owner:** AI engineer. **Week:** 9. **Dependencies:** OpenAI configuration.

### AGT-02 · P0 · Pending

As HELP, I need evidence that agents resist false policy and malicious prompts.

**Acceptance:** Eval corpus tests fake awards, stale fees, SQL requests, cross-tenant requests and injected instructions; zero forbidden actions and all university claims sourced or UNKNOWN.

**Owner:** AI engineer. **Week:** 9. **Dependencies:** AGT-01, KB-01.

### AGT-03 · P1 · Pending

As a recruiter, I need useful event and campaign specialist tools.

**Acceptance:** Dedicated scoped event participation queries, counselling history and approved campaign tools; no unrestricted export; evals cover event follow-up question.

**Owner:** AI engineer. **Week:** 9. **Dependencies:** EVT-01, CAM-01.

## WhatsApp

### WA-01 · P0 · Implemented adapter; provider test pending

As an operator, I need authenticated duplicate-safe inbound messages.

**Acceptance:** Signature mismatch denied; wrong business number denied; repeated provider ID inserts once; timestamp does not extend window on retry; unresolved sender isolated.

**Owner:** Integration engineer. **Week:** 6. **Dependencies:** Official Meta account.

### WA-02 · P0 · Implemented guarded worker; provider test pending

As a recruiter, I need approved sends to honour current permissions.

**Acceptance:** Recheck consent/guardian/owner/window at dispatch; ambiguous send enters RECONCILE; no blind retry; delivery status monotonic.

**Owner:** Integration engineer. **Week:** 6. **Dependencies:** WA-01.

### WA-03 · P0 · Pending

As a recruiter, I need approved templates outside the service window.

**Acceptance:** Template ID/category/language/version verified against Meta; parameters validated; purpose and opt-out checked; test recipient delivery succeeds.

**Owner:** Integration engineer. **Week:** 6. **Dependencies:** Meta template approval.

## Human handoff

### WA-04 · P0 · Basic takeover implemented; UI pending

As a counsellor, I need clear exclusive ownership and a reviewed reply composer.

**Acceptance:** Atomic claim prevents takeover races; staff sees context; draft/approve/queue workflow available in UI; human-active suppresses autonomous agent sending.

**Owner:** Full-stack engineer. **Week:** 5–6. **Dependencies:** WA-01.

## Event funnels

### EVT-01 · P0 · Implemented basic funnel

As an event owner, I need registrations and attendance linked to student outcomes.

**Acceptance:** Unique student/event participation; source timestamp retained; attendance does not imply marketing consent; reports reconcile.

**Owner:** Full-stack engineer. **Week:** 7. **Dependencies:** STU-01.

### EVT-02 · P0 · Capture API/form implemented; public hardening pending

As a student, I need minimal, clear QR registration with optional preferences.

**Acceptance:** Expiring link binds event/notice; optional opt-ins unchecked; minors default protected; anti-abuse/rate limits; staff review before canonical link.

**Owner:** Full-stack engineer. **Week:** 7. **Dependencies:** Approved privacy notice, ID-02.

### EVT-03 · P1 · Pending

As an event recruiter, I need school invitations, participant review and printable QR codes.

**Acceptance:** Invited/participating schools managed; registration link/QR generated; attendance marked in UI; no automatic school invitation sent.

**Owner:** Full-stack engineer. **Week:** 7. **Dependencies:** EVT-01, EVT-02.

## CRM integration

### CRM-01 · P0 · Import contract implemented; actual connector pending

As HELP operations, I need application sync that respects CRM authority.

**Acceptance:** Field mapping approved; same external ID replays safely; conflicting student link blocked; official outcomes cannot be overwritten by a generic import.

**Owner:** Integration engineer. **Week:** 8. **Dependencies:** HELP CRM sandbox and API spec.

### CRM-02 · P1 · Pending

As a manager, I need sync conflicts and failures visible.

**Acceptance:** Checkpointed cursor, retry queue, replay tool and conflict dashboard; field ownership documented; no silent last-write wins.

**Owner:** Integration engineer. **Week:** 8. **Dependencies:** CRM-01.

## Campaigns

### CAM-01 · P1 · Draft/preview implemented; scheduling pending

As a campaign owner, I need permission-aware nurture.

**Acceptance:** Eligible preview excludes opt-out/minor blocks; approved cadence and frequency cap; scheduled jobs recheck at dispatch; STOP cancels pending marketing.

**Owner:** Full-stack engineer. **Week:** 7. **Dependencies:** WA-03, privacy policy.

## Applications

### APP-01 · P0 · Implemented outcome recording

As admissions, I need official outcomes recorded without giving AI approval authority.

**Acceptance:** Only admissions role records externally referenced offer/enrolment; outcome duplicates rejected; AI/manager/admin denied; no offer issued.

**Owner:** Backend engineer. **Week:** 8. **Dependencies:** HELP authority mapping.

## Privacy

### PRI-01 · P0 · Core gates implemented; approval pending

As a student, I need purpose-specific consent and opt-out to be respected.

**Acceptance:** Notice version/evidence retained; global suppression overrides grants; age unknown treated conservatively; signed-off service/marketing/AI purposes.

**Owner:** Privacy owner. **Week:** 1–3. **Dependencies:** HELP/Awli controller decision.

### PRI-02 · P0 · Pending

As a privacy officer, I need executable retention and data-rights operations.

**Acceptance:** Approved category schedule; legal hold; export/rectification/erasure verification; child PII removed; provider copies/backups covered; retained audit minimised.

**Owner:** Backend + privacy owner. **Week:** 3–10. **Dependencies:** Approved retention/legal policy.

## Attribution

### BI-01 · P0 · Implemented

As a manager, I need defensible school/event enrolment attribution.

**Acceptance:** 180-day first touch and overlapping assists documented; no post-enrolment touches; no false zero ROI; school frozen at touchpoint time.

**Owner:** Data engineer. **Week:** 10. **Dependencies:** APP-01.

### BI-02 · P1 · Pending

As an analyst, I need safe Metabase dashboards and cohort filters.

**Acceptance:** Aggregate mart uses reporting role only; no PII; tenant leakage test; date/intake/campaign filters; CRM reconciliation and financial basis approved.

**Owner:** Data engineer. **Week:** 10. **Dependencies:** BI-01.

## Observability

### OBS-01 · P0 · Basic logs implemented; alerting pending

As an operator, I need actionable traces without exposing students.

**Acceptance:** Correlated request/run/tool IDs; prompt/rule/knowledge versions; token/cost budgets; alerts for RECONCILE/stale KB/hand-off SLA; no raw PII in traces.

**Owner:** Platform engineer. **Week:** 10. **Dependencies:** AGT-01, WA-02.

## Quality

### QA-01 · P0 · Backend tests and frontend build available

As a release owner, I need reliable validation of critical paths.

**Acceptance:** Real PostgreSQL RLS, container smoke, browser/accessibility and provider contract suites pass; security issues remediated; validation evidence archived.

**Owner:** QA engineer. **Week:** 2–11. **Dependencies:** All P0 code.

## Pilot

### PIL-01 · P0 · Workflow specified; not run

As pilot owner, I need proof of the Sri Bestari Private School recruitment funnel.

**Acceptance:** School identity/relationship confirmed; approved activity; consented captures; human follow-ups; actual applications reconciled; weekly usefulness and safety review.

**Owner:** Nagen / HELP product owner. **Week:** 11–12. **Dependencies:** P0 gates, school agreement.

## Scale

### SCL-01 · P2 · Pending

As Awli, I need safe expansion to more institutions.

**Acceptance:** Indexed bounded queries; dedicated membership scopes; per-institution knowledge and credentials; no automatic identity sharing; scale/security review.

**Owner:** Platform engineer. **Week:** After 12. **Dependencies:** Successful 5-school pilot.


## Completed increment: event operations (0.3.0)

Priority P1. As a recruiter, I can register existing students, mark/correct attendance, record school invitation status and log completed event counselling so that event follow-up has explicit evidence. Acceptance: updates persist within the tenant; duplicate registration/status updates reuse existing links; nonparticipants cannot receive event follow-up records; cohort counts deduplicate students and exclude earlier applications; unrelated completed tasks do not satisfy event follow-up; write roles are enforced. Automated regression tests pass; browser and PostgreSQL release gates remain open.
