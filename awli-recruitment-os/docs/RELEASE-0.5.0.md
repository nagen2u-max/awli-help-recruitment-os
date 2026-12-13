# Campus 360 integration · release 0.5.0 · 10 December 2026

This is an extension of the recovered 0.4.0 full-stack source, not a replacement with a static CRM. All earlier modules, tenancy and authorization checks remain present. Sri Bestari Private School remains the proposed pilot, not a verified live deployment.

## Workflow
1. Start the private synthetic environment using the README/run guide (`python3 scripts/run_local.py start --verify --foreground`). Sign in with the generated development token.
2. Create or select a recruitment event. Open Campus 360° in the staff navigation.
3. Launch the public campus landing page or generate a campus registration link for the event. Manager/recruiter permissions and configured privacy notice are required by the API (admin visibility follows existing role conventions; backend is authoritative).
4. Student opens the link, launches the standalone 3D campus in a new tab, returns to the landing page and chooses registration. No tracking or lead is created merely by viewing the campus. No ticket is passed into the Three.js page.
5. Existing consent form submits to Registration review; recruiter verifies identity before creating/linking Student 360. The signed ticket records campus channel, and the first reviewed event participation receives a campus_capture touchpoint. If participation already exists, no duplicate attribution is created. Campus channel measures link source, not proof a tour was watched.
6. Events & funnels now displays campus-link registration counts. Existing follow-up, application and enrolment workflows continue. No automated outreach or offer decisions.

Public path `/campus` works without a token for general browsing; `/campus?ticket=...` validates the existing signed seven-day registration ticket. The model is `/help-campus.html`. New-tab launch intentionally preserves existing frame-denial policy. Three.js uses a pinned CDN version and needs internet/WebGL. Campus geometry is conceptual, not verified architecture. No database migration is required for this change: existing JSON profile and touchpoint kind hold channel provenance. Existing tickets without channel remain event tickets.

## Validation and remaining gates
- 49 Python tests passed in SQLite development mode, including new campus-link authorization, tenant isolation, review, touchpoint and event-funnel test.
- Frontend TypeScript/TSX syntax transpilation and campus module syntax checked. Full Next.js build/typecheck and browser rendering could not be verified: npm registry DNS failed in this environment. The prior release's validation is historical, not a new build result.
- No live HELP CRM, Meta WhatsApp, OpenAI agent credentials, approved official rule documents, production SSO, privacy notice approval, PostgreSQL/Docker validation, hosting access or real student data were supplied. No external system changed. Never use synthetic notice or demo credentials with real students. Complete existing staging/release gates before use.
- Netlify is frontend hosting only for this architecture; the FastAPI backend and approved database must be reachable separately. Do not overwrite the existing awli-academy deployment until reviewed and validated.
