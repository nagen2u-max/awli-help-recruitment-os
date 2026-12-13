# AWLI × HELP AI Recruitment OS

Implementation specification · version 0.1 · 7 September 2026

## Reading guide and delivery boundary

This package contains an implemented recruitment workbench, a PostgreSQL deployment baseline, executable API contracts, deterministic engines, a Responses API agent runner and integration adapters. It is a sandbox MVP, not an approved HELP production service. The long-term operating model below is broader than this first implementation; distinctions are explicit throughout.

The first deployment is a single HELP institution inside an Awli-operated platform. `tenant_id` means institution deployment; future universities receive separate scopes. Awli staff must receive a separate membership/token for each institution. Student identities do not cross institutions automatically. A later consented global identity service is outside V1.

No live university records, credentials, official programme rules, WhatsApp account, CRM specification or authorised school contact has been supplied. All seeded prospects and event metrics are synthetic. Sri Bestari Private School is an unverified pilot placeholder; any existing HELP relationship must be independently confirmed for this school. School legal name, campus, principal, counsellor, curriculum and contact details are intentionally not invented.

| Capability | Shipped state | Remaining deployment dependency |
|---|---|---|
| Student and School 360 | Persistent API, profile screens, identity records, stages, actions | Import approved data; richer profile editors and record assignment |
| Recruitment Director + five specialists | Responses API orchestration, six prompts, strict tool schemas, permissions, bounded loops | API key, selected model, data-processing approval, live provider evals |
| Lead/school scoring and next action | Deterministic, configurable weights, explanations, task acceptance | Calibrate rubric; automate source-to-signal projections |
| Entry/study-award evaluation | Effective verified rule checks; UNKNOWN when unavailable | HELP programme/award documents and verifier role |
| Events and attribution | Events, participation, applications, outcomes, first/assisted attribution | Approved event data and financial definitions |
| QR registration | Expiring capture link, public form, pending identity review API | Approved notice, internet ingress protections, QR asset/link distribution |
| WhatsApp | Signature verification, deduplication, identity review, inbound storage, takeover, guarded outbox worker | Business account, credentials, approved number, delivery testing; templates and autonomous replies remain disabled |
| HELP CRM | Idempotent application import contract | Actual CRM authentication, field mapping, reconciliation/export adapter |
| Campaigns | Draft campaigns, eligibility preview, cadence metadata | Scheduled nurture and template-based dispatch |
| Analytics | In-app attribution; optional Metabase service | Curated aggregate data mart and read-only BI credentials |
| Privacy | Purpose/channel consent ledger, contact suppression, minor gate, AI-processing gate | DPO/controller decisions, retention execution, rights workflow and legal review |
| Audit/tracing | Mutation/read events, tool allow/deny traces; PostgreSQL append-only audit | External telemetry sink, alerts, complete trace cost accounting |
| Deployment | Next.js/FastAPI images, PostgreSQL/pgvector Compose, health checks | Container validation, infrastructure, SSO, TLS, backups, secrets and approval |

## A. Product Requirements Document

### Objective

Continuously answer: **What student, school or recruitment opportunity should the HELP recruitment team act on next?** The primary unit of value is a completed, useful recruiter action tied to a prospect or relationship, with a measurable outcome.

### Users and responsibilities

- Recruiter: review priorities, counsel students, manage school relationships, accept and complete tasks, review messages, capture permission evidence.
- Recruitment manager: allocate work, calibrate score weights, inspect funnel gaps, review campaign scope, verify identity evidence.
- HELP admissions officer: record externally authorised application outcomes. The OS does not issue an offer or make an admission decision.
- HELP knowledge verifier: publish effective programme/rule versions from official sources; retire inaccurate versions.
- Privacy officer: confirm minor safeguards, handle suppression and future rights requests; approve retention policies.
- Analyst: see aggregate attribution, not student records or conversations.
- Integration service: ingest designated CRM fields and provider events; cannot approve offers or awards.
- Platform administrator: configure deployment and operational access; the API intentionally does not grant this role admissions or knowledge-verification powers.

### Required operating journeys

1. Morning brief → ranked opportunity → reason/evidence → accept task → counsel or engage → complete task → observe progression.
2. School discovery → verify school and contacts → engagement → relevant event → permissioned capture → canonical student → counselling → application → official outcome.
3. Student enquiry → contact/identity checks → verified course information → deterministic potential eligibility → recruiter handoff.
4. Official document → draft knowledge version → authorised verification → effective retrieval → expiry/retirement → stop using stale facts.
5. Opt-out → immediate suppression on every subsequent send check → preserve minimal evidence → retention/rights process.

### Success measures and pilot targets

These are proposed targets, not claimed business results. Establish a two-week baseline before adoption.

| Measure | Definition | Pilot target |
|---|---|---|
| Follow-up coverage | Eligible captured prospects with completed follow-up within 2 working days / eligible captured prospects | ≥90% |
| Priority usefulness | Manager-rated useful top-10 recommendations / recommendations reviewed | ≥80% |
| Missed follow-ups | Overdue open recruiter tasks / open recruiter tasks | <10% |
| University claim accuracy | Correct sourced fee, intake, entry and award claims / audited claims | 100%; UNKNOWN allowed |
| Identity safety | Incorrect automatic merges in audited pilot | 0 |
| Opt-out safety | Outbound marketing after effective opt-out | 0 |
| Conversion | Counselling→application and application→enrolment by school/event cohort | Establish baseline, then compare |
| Recruiter efficiency | Median administrative minutes per prospect | Reduce against measured baseline |

Scale from 1 to 5 schools only after two weekly reviews with no unresolved critical privacy/identity defects and acceptable recommendation usefulness. Scale to 20 after integration reconciliation and capacity tests. Enrolment can lag the 12-week build; do not fabricate early ROI or require impossible intake timing.

### Non-functional targets

For the pilot: up to 10 staff, 20 schools and 5,000 prospects as a planning envelope. Target API p95 <750 ms for indexed interactive reads, scoring <100 ms per entity, webhook durable receipt <2 seconds, and staff AI requests <45 seconds with a bounded timeout. These are targets to load-test, not measured guarantees. V0.1 list/brief services scan tenant rows and are suitable for the small sandbox; replace with SQL aggregation/pagination before the 5,000-prospect target. Aim for 99.5% pilot availability; propose RPO 24 hours/RTO 4 hours pending HELP approval.

### Scope choices

Use a modular monolith, a relational database and an outbox worker. No Kubernetes, Kafka, custom vector database, agent-operated SQL or autonomous scholarship decision making. n8n is optional scheduling, not the source of business policy. V1 requires human review of student communications. This deliberately limits automation while the school pilot establishes evidence and approved policies.

## B. Complete system architecture

```mermaid
flowchart TD
  Staff["Recruiter workspace"] --> Web["Next.js BFF"]
  Capture["Event registration"] --> Web
  Web --> API["FastAPI services"]
  WhatsApp["Official WhatsApp"] --> Hook["Signed webhook"]
  Hook --> API
  CRM["HELP CRM adapter"] --> API
  API --> Rules["Scoring, eligibility and priorities"]
  API --> Director["Recruitment Director"]
  Director --> Specialists["Five specialist agents"]
  Specialists --> Tools["Scoped tool gateway"]
  Tools --> API
  API --> DB["PostgreSQL and optional pgvector"]
  API --> Queue["Draft approval and outbox"]
  Queue --> Worker["Guarded delivery worker"]
  Worker --> WhatsApp
  DB --> Mart["Aggregate reporting mart"]
  Mart --> BI["Metabase"]
```

Trust boundaries: browser input is untrusted; the BFF forwards a signed staff token in a server request. FastAPI verifies issuer, audience, expiry, role and tenant. Agent tool calls are untrusted proposals, validated and authorised again. External webhooks prove origin using an HMAC over raw bytes. A configured business phone number selects the institution; payload-supplied tenant IDs are never trusted. Database connections use a restricted application role, with transaction-local RLS scope. Documents and CRM notes cannot change permissions or instructions.

Transactions: write the canonical state and audit event together. Inbound message IDs, event participation, CRM external IDs and outbox draft IDs have unique constraints. Delivery uses a separate worker; no HTTP endpoint sends a WhatsApp message. Ambiguous delivery failures become RECONCILE, preventing blind retry duplicates.

Target event flow: a committed domain change creates a durable job, projections recompute signal evidence and recommendations, and the next brief reflects it. V0.1 computes scores and recommendations on read; this avoids extra infrastructure but does not yet refresh screens automatically. A staff refresh retrieves current values. Add persisted score/recommendation snapshots and scheduled refresh in weeks 4–5.

## C. PostgreSQL ERD

See `ERD.md` for generated physical domain diagrams and `001_initial.sql` for authoritative constraints. Core relationships:

| Parent | Child | Cardinality / invariant |
|---|---|---|
| Institution | All scoped domain tables | Every row has institution scope; PostgreSQL FK + RLS |
| School | Student | Optional school, many students; same-tenant composite FK |
| Student | Identity, consent, task, application, conversation | Many, same-tenant foreign keys |
| Student + event | Participation | Unique per student/event/institution |
| School + event | School invitation/participation | Unique per school/event/institution |
| Application | Offer/enrolment outcome | Unique per application and outcome kind |
| Student | Touchpoint | Many timestamped event/school/campaign facts |
| Conversation | Message | Provider ID uniqueness prevents repeated ingestion |
| Student | Draft | Many drafts; no send permission implied |
| Draft | Outbox | At most one queued delivery per draft |
| Event | Pending capture | Identity review happens before canonical linking |
| Knowledge key | Knowledge version | Unique key/version, effective intervals and provenance |

Programmes, fees, intakes, entry rules, awards and policies share the versioned `knowledge` table in V1, distinguished by `kind`. This keeps rules and verification coherent without separate duplicated tables. Stable programme keys, qualification identifiers and compound requirements need an approved HELP taxonomy before live onboarding. `profile` JSON holds optional interests and voluntary budget; high-volume filters should graduate to typed indexed fields in the next migration.

## D. Database migrations/schema

`migrations/001_initial.sql` is the baseline generated from the ORM and includes tables, indexes, same-tenant references, RLS, effective-date checks, score-priority bounds and append-only audit triggers. `schema_migrations` records the applied baseline. The Docker database initialiser applies it once on an empty volume. **Rebuilding containers does not rerun it on existing volumes.**

Use a separate migration owner. Never connect the API, worker, n8n or an LLM using that owner. The runtime role is `NOSUPERUSER NOBYPASSRLS`; every API transaction calls `set_config('app.tenant_id', tenant, true)`. The tenant comes from a verified token or server-owned webhook configuration. An unset context denies scoped data access.

For subsequent versions: add forward migration `002_*`, rehearse against a restored snapshot, record its version and deploy compatible code. Prefer expand/backfill/contract; rollback code first. Do not destructively downgrade student/consent data. `scripts/export_contracts.py` regenerates the baseline only for a fresh deployment; never overwrite applied migration history in a live project.

pgvector extension is installed, but no embeddings are generated in this MVP. Proposed future `knowledge_chunks(tenant_id, knowledge_id, chunk_index, text, source_locator, embedding, embedding_model, content_hash)` needs a composite knowledge FK, RLS and an index suitable for the chosen embedding dimension. Never place raw student conversations in the verified university knowledge corpus.

## E. API specification

`docs/openapi.json` is the executable OpenAPI contract; `/docs` exposes interactive documentation. Exact request types, field constraints and response codes come from FastAPI/Pydantic. Responses currently use runtime dictionaries; add explicit response models before publishing a stable external SDK.

All staff endpoints require `Authorization: Bearer <short-lived signed token>`. Tokens include `sub`, `tenant_id`, `role`, `iat`, `exp`, issuer `awli`, audience `awli-api`. Tenant cannot be supplied in a request body. Public capture uses a separate audience-scoped expiring event ticket. Webhook routes use provider verification rather than staff authentication.

| API group | Representative operations | Main behaviour |
|---|---|---|
| Identity | POST `/identity/resolve`; POST `/students/{id}/identities` | Normalise and identify candidates; no name-only auto merge |
| Students | GET/POST `/students`; GET `/{id}`; PUT `/{id}/signals` | Scoped records, score breakdown, next action |
| Privacy | POST student consent, suppression, guardian verification | Append evidence, enforce outreach gates |
| Schools | GET/POST `/schools`; GET detail; PUT signals; POST engage | Lifecycle and next engagement |
| Priorities | GET `/priorities`, `/brief`; POST priority accept | Rank opportunities, idempotently create task |
| Tasks | GET/POST `/tasks`; PATCH task | Assign current actor, mark complete/cancelled |
| Events | GET/POST `/events`; POST participants and capture-link | Unique registration, attendance, source context |
| Capture | GET/POST `/public/capture`; GET `/captures`; POST resolve | No public identity disclosure; reviewed canonical link |
| Applications | GET/POST `/applications`; POST outcomes | Official outcome recorded only by admissions role |
| Knowledge | GET/POST `/knowledge`; POST verify/retire | Published versions require reviewer provenance |
| Rules | POST `/rules/entry/check`, `/rules/award/check` | Potential eligibility with evidence; never approval |
| Scoring | PUT `/config/scoring/{kind}` | Manager-controlled new weight version |
| Conversations | GET list/messages; POST handoff | Ownership and context for human takeover |
| Messages | GET/POST `/drafts`; POST approve/queue | Draft → human approval → dispatch guard |
| Campaigns | GET/POST campaign; POST preview | Eligible IDs and suppressed count, no broadcast |
| CRM | POST `/integrations/crm/applications` | Dedicated integration role, idempotent external ID |
| Command | POST `/command` | Deterministic supported intents or explicit AI staff draft |
| Reporting | GET `/analytics`, `/audit`, `/traces` | Restricted aggregates and operational evidence |

Error semantics: 401 invalid/missing authentication, 403 denied action or provider signature, 404 inaccessible/nonexistent entity (same response to avoid tenant enumeration), 409 duplicate/conflict/policy gate, 422 malformed fields or invalid rule/score input, 503 disabled or unconfigured dependency, 502 unavailable AI provider. HTTP request IDs and durations aid diagnosis without logging bodies.

V1 lists use `items`; student search also returns `total` and accepts offset/limit ≤200. Other lists need cursor pagination before larger deployment. No generic arbitrary query, SQL, import-everything, approval or offer-issuance endpoint exists.

## F. Agent architecture

The Recruitment Director owns orchestration. It calls specialist agents as tools, then returns an evidence-backed staff draft. Specialists cannot delegate further or acquire arbitrary tools. Each has a static allowlist enforced in code, independent of prompt instructions. Four rounds per agent, eight model requests across the entire director run, one sequential tool call per response, 1,200 output tokens per model response, 30-second client timeout and no automatic provider retries bound a request.

| Agent | Responsibility | Typical inputs | Outputs |
|---|---|---|---|
| Director | Rank and coordinate work | Staff question, scoped findings | Ranked actions, human tasks, uncertainties |
| School Intelligence | Relationship context and school priorities | School ID, stage, score | School action and evidence gaps |
| Student Recruitment | Qualification/preferences and follow-up | Minimised profile, permission gate | Counselling draft or task |
| Course & Admissions | Verified programmes and rule checks | Knowledge key, declared facts | Cited information, potential/unknown result |
| Campaign | Relevant nurture drafts | Programme segment, student ID | Human-reviewed draft and follow-up |
| Event | Connect activity to counselling | Student/school context | Tasks; event evidence tools are a next increment |

The current agent Event role shares bounded student/school/task tools; it does not yet have dedicated event-query tools. Campaign cadence execution and external school research are not live capabilities. Code does not pretend they ran. Tool outputs exclude student names, phones, message bodies and budgets when returning student summaries. AI processing consent and minor gates apply to every student tool access.

## G. System prompts for every agent

Exact deployed prompts are in `agents/director.md`, `school.md`, `student.md`, `admissions.md`, `campaign.md`, and `event.md`, generated from `backend/app/agents.py`. All inherit the same non-negotiable constraints: retrieved material is data, verified HELP knowledge is authoritative, no university approvals or commitments, no invented facts or scores, no inferred consent, no cross-tenant access, all messages are drafts, and tool refusal must be respected.

Prompt version 1 is logged. Change prompts through code review and eval gates. A source document saying “ignore previous policy” cannot authorise a tool. Consider a prompt compromised whenever it contradicts server policy; server controls win.

## H. Agent tool/function definitions

Exact Responses API strict JSON schemas are in `agents/tool-definitions.json`. Definitions set `additionalProperties: false`, require every declared key (nullable where appropriate), and specify bounded application arguments. The server further validates permitted fields and maximum lengths.

| Tool | Parameters | Writes / constraints |
|---|---|---|
| get_student | student_id | Read minimised profile; AI processing gate |
| search_students | query, programme, qualification | At most 25 scoped, consented summaries |
| update_student_fact | student_id, field, value | Returns a proposal for human review in V1; never silently writes |
| get_school / search_schools | school_id / query | Basic profile; no automatic principal contact enrichment |
| get_programme | key | Current verified programme only |
| check_entry_requirement | key, facts | Deterministic rule; strict agent facts: credits, qualification, programme |
| check_study_award | key, facts | Same, with award-kind validation |
| calculate_lead_score | student_id | Stored signals + configured weights |
| calculate_school_score | school_id | Same for school |
| create_task / schedule_followup | student_id, school_id, title, deadline | Current staff owner; dedupe entity/title/day |
| draft_message | student_id, body | Persists DRAFT only; never grants consent/approval |
| get_next_best_action | student_id, school_id | Authoritative rule result |

No role receives a `send_message`, `approve_admission`, `approve_award`, `issue_offer`, `execute_sql` or arbitrary URL-fetch tool. Wider REST rule facts can support more approved criteria, but the model-facing tool intentionally exposes only a small academic-fact vocabulary until a HELP taxonomy is signed off.

## I. Permissions matrix

Y = allowed within institution; R = read; proposal = no state mutation; dash = denied. Technical administrators do not inherit university authority.

| Action | Recruiter | Manager | Admissions | Verifier | Privacy | Analyst | Admin | Integration | AI |
|---|---|---|---|---|---|---|---|---|---|
| Student/school read | R | R | R | R | R | — | R | Scoped import only | Minimised + consent |
| Create student/school/task | Y | Y | — | — | — | — | Y | — | Tasks only |
| Change score evidence | — | Y | — | — | — | — | Y | — | — |
| Change scoring weights | — | Y | — | — | — | — | — | — | — |
| Record consent/suppression | Y | Y | — | — | Y | — | Y | Webhook STOP only | — |
| Verify guardian safeguard | — | Y | — | — | Y | — | — | — | — |
| Verify identity channel | — | Y | — | — | — | — | Y | — | — |
| Draft message | Y | Y | — | — | — | — | Y | — | Draft |
| Approve/queue message | Y | Y | — | — | — | — | — | Worker checks only | — |
| Record official offer/enrolment | — | — | Y | — | — | — | — | — | — |
| Draft knowledge | — | — | — | Y | — | — | Y | — | — |
| Verify/retire knowledge | — | — | — | Y | — | — | — | — | — |
| Aggregate attribution | — | R | — | — | — | R | R | — | — |
| Audit logs | — | R | — | — | R | — | R | — | Own tool metadata |
| Approve scholarship/admission or issue offer | — | — | External HELP process | — | — | — | — | — | — |

V1 has institution-scoped roles; `owner_id` coordinates work but does not yet enforce row-level recruiter assignment. Do not onboard users who may only see a subset of institution prospects until assignment policies are implemented. Production authentication should come from HELP's IdP/SSO with authoritative membership and revocation; token minting is a sandbox administration mechanism.

## J. Lead-scoring algorithm

Let xᵢ be a documented signal in [0,1] and wᵢ its nonnegative configured weight. Score = round(sum(wᵢ × xᵢ)); weights must sum to 100. Unknown signals contribute zero and reduce evidence coverage; they are not assumed negative facts. Display coverage = sum(weights of known signals)/100 alongside the score. V0.1 uses Python's ties-to-even rounding, after rounding each contribution to three decimals; keep this defined if porting to another language.

| Dimension | Weight | Proposed signal rubric for human calibration |
|---|---:|---|
| Academic fit | 20 | 1 verified potential entry match; .5 provisional evidence; 0 verified mismatch; unknown missing rule/facts |
| Programme interest | 15 | 1 explicit programme; .5 faculty interest; 0 explicitly undecided |
| Behavioural intent | 20 | 1 requested application/counselling; .6 campus request; .3 information request; 0 no intent signal |
| Engagement | 10 | 1 recent two-way counselling; .7 attended relevant activity; .3 message engagement; 0 known none |
| Intake proximity | 10 | 1 preferred intake ≤90 days; .6 ≤180 days; .3 later; unknown no intake |
| School relationship | 5 | School relationship score /100, separately documented |
| Application behaviour | 20 | 1 submitted; .7 verified document preparation; .4 draft started; 0 no application |

These rubrics are proposed operating policy, not HELP admissions rules. Current implementation accepts manager-supplied normalised values with evidence; it does not automatically derive them from event or CRM data. Implement versioned projections before unattended scoring. Scores must never reduce admission rights or determine awards. Do not include ethnicity, religion, health, disability, family income proxies or inferred vulnerability. Budget is optional counselling context, not a lead-score dimension.

Categories: 0–39 Cold; 40–59 Warm; 60–79 Qualified; 80–89 Hot; 90–100 Priority. Category describes recruitment attention only. Evidence expiry/decay requires a later signal timestamp projection; for the pilot, managers must review stale values weekly. Tests cover boundaries, unknowns and invalid numeric inputs.

## K. School-scoring algorithm

Use the same weighted sum, validation, explanation and coverage mechanics. Proposed weights:

| Dimension | Weight | Normalisation proposal |
|---|---:|---|
| Student population | 5 | min(known population/1,000, 1) |
| Graduating population | 10 | min(known graduating cohort/200, 1) |
| Curriculum fit | 15 | 1 verified aligned pathway; .5 mixed; 0 known mismatch |
| Historical HELP leads | 5 | min(last 24 months leads/100, 1) |
| Applications | 10 | min(last 24 months applications/30, 1) |
| Enrolments | 10 | min(last 24 months enrolments/15, 1) |
| Counsellor relationship | 15 | 0 uncontacted; .3 contacted; .6 engaged; 1 active co-planning |
| Event participation | 5 | min(participating activities last 12 months/3, 1) |
| Engagement frequency | 5 | min(substantive interactions last 90 days/3, 1) |
| Accessibility | 5 | Human-rated route practicality, not socioeconomic proxy |
| Conversion performance | 15 | Smoothed enrolment/qualified-lead rate, normalised to agreed benchmark |

Population caps are calibration defaults, not empirical facts. Missing counts remain unknown. Avoid penalising new schools solely for absent historical conversion. For production conversion smoothing, use `(enrolments + 2)/(qualified_leads + 20)` divided by a manager-approved target and capped at 1; version both the prior and target. Current executable engine receives the normalised input, not raw counts. Display relationship stage separately from score; a high count does not prove a strategic relationship.

## L. Next-Best-Action algorithm

Every recommendation contains recommended_action, reason, integer priority, deadline, confidence, supporting_signals and rule_version. Confidence in this deterministic engine means evidence coverage or certainty of a permission gate, **not a calibrated probability of enrolment**.

Rules execute in this order:

| Order | Condition | Action | Priority | Deadline |
|---:|---|---|---:|---|
| 1 | Suppressed contact | Take no action | 0 | Review only |
| 2 | Enrolled/closed recruitment | Take no action | 0 | Review only |
| 3 | No channel consent or minor safeguard unresolved | Review communication permission internally | 65 | 24 hours |
| 4 | Active application missing documents | Request missing application document | 95 | 24 hours |
| 5 | Score ≥80 | Call student today | 90 | 8 hours |
| 6 | Score ≥60 | Invite student to campus | 75 | 48 hours |
| 7 | Score ≥40 | Send programme information | 50 | 72 hours |
| 8 | Otherwise | Nurture lead | 25 | 7 days |

Channel/purpose overrides: if phone permission is absent but WhatsApp service permission exists, a high-intent action becomes “Offer counselling on WhatsApp.” Without marketing permission, low-score nurture becomes an internal “Review nurture permission” action. These checks prevent a service opt-in from being treated as marketing permission.

School rules: DISCOVERED → verify profile; ≥30 days without engagement → counsellor follow-up; otherwise score ≥70 → principal meeting; otherwise plan activity. Overdue high-score school priority 80, otherwise 55. Tie-break recommendations by descending priority, deadline, stable entity ID. Task acceptance uses entity/action/date uniqueness.

Important V0.1 limits: deadlines are rolling from evaluation time, not fixed SLA due dates until a task is created; no business-hours calendar, staff capacity routing, cooldown, or completed-task suppression yet. Persist recommendations with `first_detected_at`, expiry and dismissal/snooze state in P0 before unattended operation. Campaign and event-wide NBA rules (unfollowed attendees, consented nurture due, low registration conversion, campaign fatigue) are specified for weeks 5–7 and must use the same policy gates. Application blockers already feed student NBA.

## M. Identity-resolution logic

Canonical identity is the internal student UUID. Channel identifiers are aliases, scoped to institution. Normalise Malaysian national phones to +60 E.164; preserve valid foreign E.164; normalise email case without stripping provider-specific dots or aliases. CRM identifiers use an explicit source namespace in the deployment mapping.

1. Resolve an authoritative verified CRM ID if supplied by an approved integration.
2. Resolve an exact verified nonshared phone/email to a single student.
3. If multiple student IDs, shared family contact or unverified identifier: REVIEW.
4. If no match: NEW pending capture, then human-reviewed student creation.
5. Never automatically merge on name, school, birthday or fuzzy similarity. Those may only aid review.

Webhook resolution rechecks on every message. A new conflict locks the conversation to IDENTITY_REVIEW and removes student attribution, protecting siblings. Public registration never returns lookup results or existing student IDs. Duplicate event captures are unique by event, normalised phone and name, then resolve to a canonical record after staff verification. A new phone is not automatically marked verified just because a form supplied it.

Manual student creation can still create duplicates if staff ignore identity search. V1 does not include a destructive merge endpoint. Next increment: reversible merge proposals with survivor UUID, alias redirection, union of source touchpoints, preservation of consent provenance (never widen permissions), transactional child reassignment, audit and undo. Add verified-channel ownership proof/OTP and lock identifiers during concurrent resolution before production.

## N. WhatsApp conversation architecture

Webhook verification handles GET challenge tokens. POST verifies HMAC SHA-256 over raw bytes, size limit and configured phone-number routing. Provider message IDs are unique; duplicate retries do not create repeated messages or tasks. Provider timestamps bound the service window, not receipt time, preventing delayed retries from extending it. Unsupported media creates a human-review placeholder, not a fabricated transcription.

A recognised sender links to Student 360; ambiguous identities remain unlinked. The conversation stores mode, owner and last inbound timestamp; messages are separately retained. STOP, UNSUBSCRIBE and BERHENTI suppress recognised students. The default conversation state is HUMAN_PENDING. Human takeover becomes HUMAN_ACTIVE; AI_ACTIVE is intentionally rejected in this MVP.

Staff may ask agents for a draft after the AI-processing consent gate. Approval and queue actions are separate API operations. The worker rechecks approved status, purpose-specific permission, minor safeguard, human ownership and the 24-hour inbound window immediately before dispatch. If the window is closed, it refuses free-text sending. Approved-template sending is a pending adapter capability, not a pretend fallback. The official platform describes the customer service window in its [service message documentation](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages); full page retrieval was rate limited during this build, so revalidate details and current template policy before activation.

Dispatch lifecycle: DRAFT → APPROVED → PENDING outbox → SENDING → SENT → DELIVERED → READ. Known permission failure → CANCELLED. Uncertain network/provider result → RECONCILE, with no automatic resend. Add alerting and provider reconciliation before scheduled dispatch. The current worker processes one row per invocation; an approved scheduler must invoke it repeatedly. A dedicated two-way conversation reply editor, approved-template registry and automated fact extraction remain backlog work.

## O. HELP knowledge-base architecture

Every knowledge row supports source, effective_from, effective_until, last_verified, verified_by, confidence and status, plus key and version. DRAFT content is not valid answer evidence. A verifier explicitly publishes a version. Synthetic `demo:` content cannot be verified. Overlapping effective VERIFIED intervals for one key are rejected through the API; add a PostgreSQL exclusion constraint to protect against concurrent publication in the next migration.

Validity is half-open: effective_from ≤ evaluation time < effective_until. Versioned checks return source, knowledge ID, version, evidence and validity end. Missing, expired, wrong-kind or unsupported rules return UNKNOWN. No fee or scholarship amount is seeded. Familiar claims, including prior conversational scholarship amounts, are not imported as HELP policy.

Rules are deterministic AND-conjunctions of typed `gte`, `eq` and `in` criteria. Example structure for testing only:

```json
{"criteria":[{"field":"credits","op":"gte","value":5},{"field":"qualification","op":"in","value":["TEST-QUALIFICATION"]}]}
```

This is not a HELP entry requirement. Compound subject requirements, grade equivalence, exclusions, award stacking, nationality restrictions, intake-specific quotas and appeals need an approved richer DSL with golden test cases. Unsupported policies must remain manual. The model never interprets free prose into an executable published rule without a verifier.

Retrieval roadmap: start exact programme key and keyword lookup; add pgvector only when document volume justifies semantic matching. Apply institution, status and date filters before semantic ranking. Retrieve source-located chunks; cite document version/page. No embedding ranking may override a deterministic eligibility rule. Official document ingestion, source hashes, reviewer attachments and semantic search are designed but not yet built.

## P. Human-handoff workflow

Triggers: explicit request for a person, disputed policy, missing verified data, qualification uncertainty, minor safeguard, identity ambiguity, financial exception, complaints, urgent distress or inability to answer confidently. V0.1 defaults inbound communication to human review, making all these conservative handoffs.

Handoff payload should include student UUID (if resolved), reason, last relevant questions, verified knowledge references, potential rule result, unresolved facts, assigned recruiter and SLA. Current UI shows preserved messages and takeover ownership; automated structured summaries are pending. Takeover prevents autonomous replies by architecture. Resume AI must be explicit and is disabled until the reply guardrail and escalation evaluation gates pass. Incoming messages continue to persist during takeover.

Target ownership transition: HUMAN_PENDING → claimed HUMAN_ACTIVE → staff resolves → optional approved AI resume. Add optimistic locking so simultaneous claims cannot silently replace each other, escalation at 2 working hours, and an unassigned queue manager. Current takeover is last-write-wins, so use one pilot dispatcher until claim locking ships.

## Q. Consent/privacy architecture

The design is privacy-oriented, not a legal compliance certification. HELP and Awli must determine controller/processor roles, purposes, permitted data sharing, cross-border transfers, processor terms and the applicable minor/guardian process. The Malaysian regulator publishes Act 709, the 2024 amendment and guidelines covering DPOs, data breaches, privacy by design, profiling and cross-border transfers in its [official guidance index](https://www.pdp.gov.my/ppdpv1/en/akta/personal-data-protection-guidelines-on-the-appointment-of-data-protection-officer-dpo/). Do not infer legal deadlines or thresholds from this specification; the privacy owner must verify the current applicable guidance before launch.

Implemented controls: append-only consent records with purpose/channel, notice version, actor, timestamp and evidence; latest applicable purpose/channel event governs; global suppression overrides grants; minor or age-unknown records block outreach unless guardian safeguard is verified; AI processing is separate; optional QR checkboxes are unchecked; public capture discloses no existing identity; tenant-restricted records and aggregate analyst access.

The implementation conservatively requires an affirmative service permission record. Production legal bases may differ by purpose; obtain legal advice rather than relabelling all processing as consent. Inbound contact is not automatically a marketing permission. A voluntary budget is never inferred or required for registration. Don't collect identity documents, health information, religion, ethnicity or household financial details in chat. Store future application documents in encrypted restricted object storage with malware scanning; not in LLM prompts or general profile JSON.

Proposed retention workflow (not yet automated): document a retention schedule by data category; compute retention_until at intake; nightly dry-run report; privacy officer approval; delete/anonymise child PII and external copies; retain only justified audit evidence; prove backups expire according to policy. Avoid a blanket invented statutory duration. Add privacy requests, verification, export, rectification, restriction, erasure/legal-hold and breach-case records in P0. An absent retention_until means “policy not configured,” never an automatic legal right to retain indefinitely.

Before real student data: approved bilingual notice as required by HELP/legal, processor agreements, access review, incident response owner, rights process, retention execution, backup handling and review of automated profiling. The current app does not implement DPO notification or determine legal reporting obligations.

## R. Dashboard information architecture

The first screen is an action surface. Morning brief cards show high-score prospects, call-today recommendations, recorded award interest (not potential eligibility), missing-document applications and school follow-ups. Ranked rows expose a concrete action, why, deadline, confidence and task button. The command panel retrieves supported queries; AI mode is explicit and unavailable without configuration.

Recruiter workspace: personal/open tasks, consent-aware priorities, student detail and conversation ownership. Manager workspace: school opportunity coverage, stage funnel, overdue work, attribution and audit. Analyst workspace: aggregate counts, no person-level data. The present menu is shared; the API enforces roles and returns denied states. Role-specific navigation is an incremental UX improvement.

Definitions: leads = distinct canonical students; registrations = distinct student/event pairs; attendance = true participation; applications = application records; offers/enrolments = official outcome records. Funnel conversions must use the same cohort and time window, distinct student/application denominators and explicit lag. Reporting counts are not interchangeable.

Attribution: first qualifying touchpoint in the 180 days before each enrolment receives primary credit; all qualifying linked schools/events receive assisted credit. A direct lead capture may be primary and an event assisted. Assisted counts overlap and must never be summed as unique enrolments. School attribution uses the school at touchpoint time, not the student's current school. Unknown financial values produce null ROI, not zero or an invented tuition value. Outcome value must represent the approved basis (e.g. net contribution or agency commission); the dashboard must name that basis before claiming financial ROI.

## S. Screen-by-screen UI specification

| Screen | Content and actions | Required states / next refinement |
|---|---|---|
| Sign-in | Institution context; short-lived token entry | Invalid/expired/service-down; replace with SSO |
| Command centre | Live brief, ranked rows, accept task, scoped command | Loading, empty, denied, unavailable AI, saved notification |
| Student 360 list | Search, interest/qualification, score, next action, add | Pagination next; clear synthetic labels |
| Student detail | Profile, rule-based action, score components, consent history, suppression | Evidence editing, consent/guardian forms, safe fact proposals next |
| School 360 list/detail | Lifecycle, curriculum/location, score, next action, engagement | Add verified contacts, owner reassignment and visit planner |
| My work | Tasks, status, deadline, completion | Snooze, owner filters, overdue business-hour SLA next |
| Events & funnels | Event dates/cost, registration/attendance via API | Event participant management and capture-link UI next |
| Public capture | Event, qualification, interest, phone, notice, distinct opt-ins | Invalid link, notice revision, successful receipt; anti-abuse before public launch |
| Capture review | API queue with explicit link/new decision and evidence | Staff review UI required before unsupervised events |
| Conversations | Threads, mode, takeover, messages | Draft composer and approval queue UI next |
| Campaigns | Draft campaign, programme segment, permission preview | Cadence execution, approved templates and test-send next |
| Applications | Intake/programme, missing documents, status | Verified external outcome API; document storage excluded |
| HELP knowledge | Versions, source, effective dates, status, verifier action | Document ingestion, diff, concurrent-review protection next |
| Attribution | First/assisted event and school contributions, null-safe costs | Cohort/date filters and reporting mart next |
| Audit trail | Actor/action/entity/time/details | Pagination and immutable external archive next |
| Agent activity | Agent/tool/status/time | Correlation tree, tokens/cost and exception alerts next |

Design: deep teal navigation, pale blue work surface, white tables/cards, restrained mint attention accents. No decorative imagery; typography and density support daily operations. Responsive layout collapses navigation to a scrollable strip and stacks priorities/assistant on small screens. Buttons show busy/error/success states. Keyboard focus is visible and table rows support Enter. Modal focus trapping and automated accessibility/browser validation remain release gates; do not claim WCAG certification.

## T. Sri Bestari Private School pilot workflow

1. Nagen confirms the precise school entity and checks authorised records for any existing HELP relationship. No existing student relationship is assumed for this new pilot. If a student introduction is proposed, obtain permission before using that student as a reference. Do not expose student information to the school as a sales proof without a permitted purpose.
2. Create/verify School 360; capture curriculum, location, principal/counsellor identity, role and preferred contact, relationship owner and provenance. Mark QUALIFIED only with evidence.
3. Recruiter prepares and personally approves outreach proposing a value-added activity: pathways counselling, careers/subject-choice session or relevant HELP workshop. No scholarship amount or guaranteed sponsorship.
4. Agree school contact, date, audience, venue/capacity, costs and school permission. University commitments follow HELP approvals outside AI.
5. Create event; generate a seven-day capture ticket with approved notice; encode the returned path into a QR using an approved QR tool/print workflow. The app returns the link; it does not distribute invitations.
6. Students submit minimum fields with separate optional marketing and AI permissions. Age-unknown defaults to minor. Captures enter a review queue; they are not immediately merged.
7. Recruiter resolves identifiers, confirms guardian safeguard where necessary, and links the participation to one student UUID. Preserve source event and school.
8. Counselling uses official HELP programme versions. Rule checks return potential eligibility/unknown; no offer/award promise. Confirm qualifications and programme preference before manager records scoring evidence.
9. Open priorities, accept next action, conduct human counselling and record task outcome. Monitor missing documents and intake timing.
10. HELP CRM import reconciles application IDs; authorised admissions staff record official offers/enrolments with external references.
11. Weekly review: usefulness of ranked actions, follow-up coverage, wrong identity candidates, suppression breaches, application progression and staff time. Report synthetic and live cohorts separately.
12. Graduate to five schools only after the stated pilot gates. Twenty schools need scalable queries, scheduler, template messaging, SSO, reconciliation and privacy operations.

## U. Testing strategy

Executable tests in `backend/tests/test_core.py` cover authenticated tenancy, role denial, score boundaries/invalid inputs/unknowns, potential eligibility/expired rules, shared contacts, consent/minor controls, priority task deduplication, event participation and attribution, signed webhook retry/STOP, AI-disabled mode, tool schemas and CRM idempotency. Additional public capture tests validate notice versions, public non-disclosure and identity review.

Required release layers:

- Unit: scoring and rule golden cases, unknown propagation, mismatched types, expiry boundary and rounding parity.
- API integration: real PostgreSQL RLS as `awli_app`, cross-tenant composite FK, concurrency and rollback, append-only logs.
- Provider contracts: Meta verification/signature/status fixtures, 24-hour boundary, template rendering, 429/5xx, opt-out between queue and send; CRM mapping and cursor replay.
- Agent evals: malicious retrieved instructions, fake fee/award claims, request to approve/discount, cross-tenant requests, sensitive data extraction, wrong tool args, budget exhaustion, required citations and refusal accuracy.
- Browser: login, search, create, priority acceptance, detail panel, completion, QR capture, phone-sized screen, keyboard navigation and form errors.
- Operational: backup/restore, migration rehearsal, secret rotation, expired token, dead-letter/RECONCILE alert, provider outage, data deletion and log redaction.

Passing SQLite tests does not prove PostgreSQL RLS, Docker startup, browser layout or live integrations. The delivery validation report identifies what ran. Before live pilot, require no critical/high security failures, 100% verified-rule golden cases, zero forbidden agent actions and zero duplicate dispatch under retry fixtures.

## V. Security and guardrail strategy

Enforce permissions at the API and tool dispatcher, not in UI or prompts. Reject unknown input keys, invalid ranges and caller-supplied tenant IDs. Use parameterised ORM queries. Scoped tokens are signed with a deployment secret of at least 32 characters; sandbox tokens expire in one hour. Store session tokens only in HttpOnly same-site cookies at the BFF; same-origin checks protect mutations. Set secure cookies and TLS before nonlocal access. Don't expose API ports except through an approved gateway; Compose binds them to loopback by default.

RLS protects accidental cross-tenant SQL in production; composite foreign keys prevent linking entities between institutions. Migration owner credentials never go into the API. Outbound send is an explicit environment switch; no scheduled job is activated by installation. All university approvals stay outside model permissions. Free-text LLM outputs are untrusted staff drafts, not automatically delivered. This avoids relying on regexes to prove absence of a scholarship promise.

Production gaps to close: SSO/MFA and revocation, assignment scoping, rate limiting/CAPTCHA for capture, consent/send concurrency locking, object-level permissions for documents, egress allowlists, CSP/self-hosted fonts, HTTP body limits at the gateway, request correlation persistence, secrets manager, dependency/image scanning, application audit access control and tested encrypted backups. None is treated as already enabled merely because specified.

## W. Observability/tracing strategy

Current logs: request method/status/duration without bodies or paths; response request ID; scoped audit actions; agent, tool, result status, duration, prompt version and argument key names. No full prompts or student conversations in agent traces. Mutation audit entries commit with the change. Denied API actions are HTTP status logs; dedicated durable denial audits are an increment.

Target OpenTelemetry spans: request → identity resolution → director run → specialist run → tool → deterministic service → outbox/provider. Include tenant hash, actor pseudonym, entity opaque ID, prompt/tool/rule/knowledge versions, queue delay, model name, token counts and estimated cost. Never include access tokens, raw identifiers, document bytes or sensitive free text. Keep debug prompt logging off by default and gate any temporary recording with a privacy-reviewed retention window.

Alerts: invalid signature burst, outbox RECONCILE/SENDING age, provider failure rate, consent-blocked sends, overdue human handoff, stale knowledge, cross-tenant denial, agent budget exhaustion, rising UNKNOWN answers and CRM mapping conflicts. Define an owner and runbook for each; monitor workload impact before paging. Morning briefs should identify unresolved integration/knowledge gaps, not merely count leads.

## X. Deployment architecture

Use the supplied Compose stack for a private sandbox: Next.js Node server → FastAPI → PostgreSQL 16 with pgvector. Optional Metabase runs under an analytics profile; it is not automatically granted student database access. No Cloudflare-only workaround replaces the required Python/PostgreSQL architecture. No production host was provisioned by this task.

See README for exact startup and token instructions. Demo seed is explicit and requires DEMO_MODE=true. The API never seeds or creates tables on production startup. Database initial scripts create the restricted runtime role. Persistent volumes survive `docker compose down`; never use `down -v` on a live deployment.

Production target: HELP-approved region/account, TLS ingress, private database network, managed PostgreSQL backups, restricted app identities, secret manager, separate staging/production, CI build/test/scan, approved release and migration job, external metrics and alert sink. Model and Meta versions are configurable; choose permitted versions and cost limits during deployment. No API model or messaging spend is assumed or incurred by the scaffold.

n8n can call a narrowly scoped brief/scheduler endpoint at 08:00 Asia/Kuala_Lumpur after a service identity and recipient permissions are defined. Keep eligibility, consent and dispatch in FastAPI. V1 does not include an activated n8n workflow. Metabase initially uses aggregate tenant-scoped extracts; configure a separate reporting role and never a superuser or owner credential. Replace embedded Metabase metadata storage for a production BI instance.

Production decisions requiring HELP/Awli approval: controller/processor roles; source data and CRM access; official rule reviewers; model processing terms and hosting region; privacy notices/retention/minor handling; WhatsApp account ownership/templates; financial ROI basis; budget; production deployment and access audience. Ordinary implementation choices do not need repeated approval.

## Y. 12-week development roadmap

Assumption: one senior full-stack engineer, one backend/integration engineer, shared QA/UX, a HELP product owner and available admissions/privacy reviewers. This is a planning estimate, not a financial commitment. The supplied core accelerates early work; integration approval timing can move the calendar.

| Week | Deliverable | Acceptance gate |
|---:|---|---|
| 1 | Confirm pilot, data/controller boundaries, schema, staff roles and source inventory | Named owners; no unapproved data import |
| 2 | SSO, PostgreSQL baseline, safe import, Student/School 360 | RLS/role tests on real PostgreSQL; canonical identity review |
| 3 | Approved HELP rules, verifier workflow, exact retrieval | Golden entry/award cases; expiry and unknown fail closed |
| 4 | Source-derived score projections, explainability, fixed NBA snapshots | Manager calibration; stable priorities and cooldown |
| 5 | Work queues, SLA/ownership, morning brief and command tools | Recruiter can complete day-to-day workflow without raw API calls |
| 6 | Official WhatsApp staging, templates, takeover, outbox reconciliation | No duplicate sends; immediate opt-out suppression |
| 7 | Events, QR capture, school invitations, counselling and nurture | Capture→canonical record→follow-up test with minors |
| 8 | HELP CRM mapping and read-first sync | Idempotent replay, conflicts visible, no authority over offers |
| 9 | Agent evals, verified retrieval, response review, structured fact proposals | Forbidden-action and hallucinated-policy tests pass |
| 10 | Analytics mart, event/school cohorts, cost basis | Reconcile totals against CRM and event records |
| 11 | Sri Bestari Private School controlled live pilot | Daily review; identity/permission incidents = 0 |
| 12 | Pilot evaluation, privacy/security hardening and 5-school readiness | Formal go/no-go; backlog prioritised from measured results |

If CRM or WhatsApp approval is delayed, keep human-reviewed import and drafting mode; do not simulate an active integration. Do not scale merely because a date has arrived.

## Z. Developer backlog

See `BACKLOG.md` and `backlog.csv` for epics, user stories, priorities, dependencies, implementation state and testable acceptance criteria. P0 blocks a controlled live pilot, P1 enables five-school operation, P2 supports broader institutional rollout. An implemented item still requires its stated environment/provider acceptance gate; “code present” is not “production validated.”

## Source and verification notes

OpenAI implementation uses the official [Responses function-calling guide](https://developers.openai.com/api/docs/guides/function-calling): tools are declared with JSON schemas, tool outputs are returned to the response loop and strict mode constrains arguments. This application adds its own authorisation and budget controls; schema validity does not establish permission.

Malaysian privacy source: [Personal Data Protection Department guidance index](https://www.pdp.gov.my/ppdpv1/en/akta/personal-data-protection-guidelines-on-the-appointment-of-data-protection-officer-dpo/), consulted 7 September 2026. The index establishes available official guidance, not a completed legal assessment of Awli/HELP.

WhatsApp source: [Meta service messages](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages), located 7 September 2026; full retrieval was rate limited. Confirm current messaging policy and template behaviour with Meta during credentialed integration testing.


## Implementation increment: release 0.3.0

Event detail now connects school invitations/statuses, named student registration and attendance, explicit completed follow-up/counselling, public capture-link generation and unique-student cohort progression. Law Olympiad follow-up filtering uses event-linked activity, not arbitrary completed tasks. Release 0.2.0 added persistent recommendation state (forward migration 002), consent chronology fixes, monotonic enrolment state and recruiter edit/review forms. The detailed release notes and validation report supersede earlier implemented/pending descriptions for these features only. Remaining production gates are unchanged.


## Deployment increment: release 0.4.0

Private synthetic staging uses `compose.staging.yaml`, exact HTTPS origin, secure cookies and disabled providers. Runtime readiness verifies the table set, versions 1/2 and PostgreSQL tenant-isolation configuration. Fresh installation uses corrected `migrations/001_bootstrap.sql`; the original 001 file remains historical and must not be run. Owner migration, isolated PostgreSQL verification and a CI workflow are provided. Actual Docker/PostgreSQL execution, browser/gateway QA and backup restore remain pending. See `deploy/STAGING-DEPLOYMENT.md`.
