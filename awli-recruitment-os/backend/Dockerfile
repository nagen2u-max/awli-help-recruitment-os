FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 awli
COPY backend/app ./app
COPY scripts/deployment_preflight.py ./scripts/deployment_preflight.py
COPY scripts/migrate.py ./scripts/migrate.py
COPY migrations ./migrations
USER awli
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
