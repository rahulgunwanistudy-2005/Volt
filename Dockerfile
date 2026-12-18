FROM node:24-alpine AS web
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web ./
RUN npm run build

FROM python:3.12-slim AS app
WORKDIR /app
ENV PYTHONPATH=/app/packages/engine PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/app/.embeddings
COPY pyproject.toml .
RUN pip install --no-cache-dir ".[semantic]"
COPY packages/engine packages/engine
COPY services services
COPY data/catalogue data/catalogue
COPY data/sample/calendar.ics data/sample/calendar.ics
COPY evals/reports evals/reports
RUN HF_HUB_DISABLE_XET=1 python -m qm.retrieval
COPY alembic.ini .
COPY --from=web /web/build /app/public
RUN useradd --uid 10001 --create-home qm && chown -R qm:qm /app/.embeddings
ENV SEMANTIC_ENABLED=1
USER qm
CMD ["sh", "-c", "exec uvicorn services.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
