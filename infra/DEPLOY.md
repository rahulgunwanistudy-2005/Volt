# Run and deploy Quartermaster

## Local Compose

Install Docker with Compose. From the root of the repository run:

```sh
docker compose up --build
curl -fsS http://localhost:8080/api/health
```

Open [the local site](http://localhost:8080). Compose builds the static web app, applies the migration, starts the API and runs the retention worker. PostgreSQL remains on the private Compose network.

## Local development

```sh
uv sync --python 3.12
npm ci --prefix apps/web
PYTHONPATH=packages/engine uv run uvicorn services.api.main:app --port 8026
```

In a second terminal, run `npm run dev --prefix apps/web`. The API uses temporary process memory without `DATABASE_URL`. Configure optional local model use with `OLLAMA_ENABLED=1` after `ollama pull qwen2.5:3b`.

## Free public hosting

For full Compose operation, provision a VM eligible for Oracle Always Free in your home region. Use a DNS name pointed to the VM. Open TCP 80 and 443 and set `SITE_ADDRESS=your-hostname` and `COOKIE_SECURE=1` in the untracked `.env`. Use filesystem and volume encryption for the database on the host. If using an external managed Postgres instance, provide its authenticated TLS connection URL via the Compose environment and keep worker and migration on the same DSN. Free capacity may depend on account, home region and quota. [Oracle Free Tier](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm)

For a free portfolio demo when no VM is available, deploy the Dockerfile as a single Render web service with `COOKIE_SECURE=1`, health check `/api/health`, and no database URL. The public UI, audit, catalogue JSON/CSV and fictional workspace all run in one service. The free instance spins down after 15 minutes of inactivity. Workspace state is process-local and is lost when the service sleeps or restarts. [Render Free](https://render.com/docs/free)

Verify the root, health endpoint, JSON, CSV and a complete sample flow in a fresh browser. Configure a free monitor to report health failures. Add the judging tag after the logged-out verification. Record the exact host and limitations in the submission.

Current status: local built app verified. No public deployment or uptime monitor has been configured in this workspace.
