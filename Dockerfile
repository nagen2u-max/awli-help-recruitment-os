FROM node:22-bookworm-slim AS web
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends unzip && rm -rf /var/lib/apt/lists/*
COPY AWLI-HELP-Recruitment-OS-v0.5-Campus360.zip /tmp/source.zip
RUN unzip -q /tmp/source.zip -d /src
WORKDIR /src/awli-recruitment-os/frontend
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm ci --no-audit --no-fund && npm run build
FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 BACKEND_URL=http://127.0.0.1:8000
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY --from=web /src/awli-recruitment-os/backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 awli
COPY --from=web /src/awli-recruitment-os/backend/app ./app
COPY --from=web /src/awli-recruitment-os/agents ./agents
COPY --from=web --chown=awli:awli /src/awli-recruitment-os/frontend/.next/standalone ./web
COPY --from=web --chown=awli:awli /src/awli-recruitment-os/frontend/.next/static ./web/.next/static
COPY --from=web --chown=awli:awli /src/awli-recruitment-os/frontend/public ./web/public
COPY railway-start.py ./railway-start.py
USER awli
CMD ["python","railway-start.py"]
