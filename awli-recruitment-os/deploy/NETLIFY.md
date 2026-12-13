# AWLI × HELP: Netlify frontend deployment

Pilot: **Sri Bestari Private School**. This guide assumes “netify” refers to Netlify. No account changes or live deployment have been made.

## Architecture

Netlify hosts the Next.js frontend and its server-side API proxy. The existing FastAPI service and PostgreSQL database require a separate approved backend deployment. The Docker staging configuration is a backend-host option; Netlify does not run this Compose stack. There is no need to move university credentials or database access into the browser.

Netlify supports Next.js server functionality through its automatic OpenNext adapter. The existing session/API proxy must run as server functionality; uploading the source ZIP as a static site is insufficient. [Netlify Next.js documentation](https://docs.netlify.com/build/frameworks/framework-setup-guides/nextjs/overview/).

## Netlify project configuration

Connect an approved Git repository containing the extracted `awli-recruitment-os` contents at its root. Preserve any existing production site; configure a separate private staging project or branch only after the intended site is identified. The supplied root `netlify.toml` sets:

| Setting | Value |
|---|---|
| Base directory | `frontend` |
| Build command | `npm run build` |
| Publish directory | `.next` (relative to base) |
| Node.js | 22 |
| Next.js adapter | Netlify automatic detection |

The existing Docker/standalone deployment remains available separately. Netlify adapter execution has not been tested here. A successful ordinary Next.js build is not proof of a successful Netlify deployment.

## Environment settings

Set these through Netlify project settings, with access for both Builds and Functions where scopes are available. Redeploy after changes. Build variables alone may not reach server runtime. [Netlify environment-variable documentation](https://docs.netlify.com/build/configure-builds/environment-variables/).

| Variable | Value to supply |
|---|---|
| `BACKEND_URL` | Approved HTTPS FastAPI origin, without trailing slash; never `localhost` or `http://api:8000` |
| `APP_ORIGIN` | Exact HTTPS frontend origin used by testers, without trailing slash |
| `COOKIE_SECURE` | `true` |

Do not import the entire backend environment file into Netlify. Database owner passwords, the staff token-signing secret, Meta credentials and OpenAI keys belong only to their backend service. Never prefix secrets with `NEXT_PUBLIC_`.

For a custom domain, `APP_ORIGIN` must match that domain. Preview URLs have different origins: assign a dedicated staging origin and context-specific configuration. Do not weaken the proxy's same-origin check to accept arbitrary preview domains. Netlify's label “production deploy” is separate from the backend `AWLI_ENV` setting; keep the backend in **staging** for this synthetic pilot.

## Backend requirements

Provide an approved HTTPS FastAPI endpoint reachable from Netlify server functions, with `/ready` passing. Keep PostgreSQL private. Netlify cannot reach a backend bound only to another host's loopback address: the approved backend reverse proxy must provide TLS and appropriate access controls. The existing app authenticates staff requests with signed tokens; no permissive browser CORS configuration is needed because the browser uses the same-origin Netlify proxy.

Set backend `AWLI_ENV=staging`, `DEMO_MODE=true`, `COOKIE_SECURE=true`, the same exact frontend `APP_ORIGIN`, and leave `AI_ENABLED=false` / `WHATSAPP_SEND_ENABLED=false`. Apply the corrected PostgreSQL bootstrap and runtime-role checks described in `STAGING-DEPLOYMENT.md`. Protect staging access and keep all captures synthetic. Real student deployment remains blocked pending SSO, approved data access and privacy operations.

## Acceptance before sharing

Check the actual Netlify build/adapter logs; frontend HTTPS; unauthorised access denial; sign-in, secure cookies and sign-out; Student/School 360; event roster and attendance; same-origin rejection; backend outage handling; and the database's readiness/tenant checks. Test browser behaviour on the deployed site. Do not enable automatic deployment of unreviewed pull requests against a real-data backend.

## Information needed to proceed

1. The existing Netlify site URL or project name, plus whether it already serves another live site.
2. Whether FastAPI/PostgreSQL hosting already exists, and its provider if it does.
3. The approved repository or a supported account connection for deployment access.

Share site/repository URLs, not passwords, tokens or database connection strings. Hosting expenditure, DNS changes and publication remain separate concrete deployment decisions.
