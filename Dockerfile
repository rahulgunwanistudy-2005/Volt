FROM node:24-alpine AS web
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web ./
RUN npm run build

FROM python:3.12-slim AS app
WORKDIR /app
ENV PYTHONPATH=/app/packages/engine PYTHONUNBUFFERED=1
COPY pyproject.toml .
RUN pip install --no-cache-dir .
COPY packages/engine packages/engine
COPY services services
COPY data/catalogue data/catalogue
COPY alembic.ini .
COPY --from=web /web/build /app/public
RUN useradd --uid 10001 --create-home qm
USER qm
CMD ["sh", "-c", "exec uvicorn services.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
