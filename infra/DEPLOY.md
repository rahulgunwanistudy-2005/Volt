# Run and deploy Volt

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

The [public Render preview](https://quartermaster-ledger.onrender.com/) uses the free single-container configuration. Compose was validated against an isolated Postgres instance locally. An external uptime monitor is pending.

## Opt-in founder email

The Compose worker can send one Monday brief per configured workspace to its founder using Resend Free. Set `RESEND_API_KEY`, a verified `DIGEST_FROM`, the consenting founder's `DIGEST_TO`, and their `DIGEST_WORKSPACE_KEY` from `/api/workspace/digest-key` opened in the founder's session. The key identifies a workspace for delivery and cannot log in. The worker schedules Monday 08:00 UTC or later and sends only if that workspace is still active at delivery. It uses a durable job key and a Resend idempotency key. Leave these settings empty to disable delivery. The live free preview has no email credentials. [Resend free limits](https://resend.com/pricing)

The Docker build includes the pinned BGE embeddings model. For non-Docker development, install with `uv sync --extra semantic`, prime the model with `PYTHONPATH=packages/engine uv run python -m qm.retrieval`, then set `SEMANTIC_ENABLED=1` when starting the API. Search otherwise uses BM25.

## Monday email digest

The digest runs only in the self-hosted Compose setup, because the worker reads the workspace from Postgres. It sends to one address you choose, every Monday after 08:00 UTC.

1. **Sender (`DIGEST_FROM`).** In Resend, use `Volt <onboarding@resend.dev>` to start. Resend's test sender only delivers to the email address of your own Resend account. To send from your own address, add your domain under Resend → Domains, add the DNS records it shows, wait for “Verified”, then use something like `Volt <brief@yourdomain.com>`.
2. **Recipient (`DIGEST_TO`).** Your own email. With the test sender it must be the address you signed up to Resend with.
3. **Workspace (`DIGEST_WORKSPACE_KEY`).** Start the stack with `docker compose up --build`, open http://localhost:8080, set up your workspace (upload a statement, confirm merchants, add a workflow step), then open Trust → “Email me the Monday brief” → “Show my workspace key” and copy the 64-character key. Treat it like a password.
4. Put the three values in `.env` next to `RESEND_API_KEY`, then run `docker compose up -d` so the API and worker pick them up.
5. Send one test now: `docker compose run --rm worker python -m services.worker.digest --send`. Without `--send` it prints a preview.

The opted-in workspace is kept for a year instead of 24 hours so it survives to Monday. Delete everything on the Trust page still removes it.
