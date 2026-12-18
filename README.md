# Quartermaster

Quartermaster audits a founder’s AI subscriptions and compares five ways to do a recurring task. Every recommendation shows the assumptions and leaves the decision with the founder.

![30-second Quartermaster demo](design/qa/demo.gif)

## Try it

[Open the free public preview](https://quartermaster-ledger.onrender.com/). The first request may wake the service.

```sh
docker compose up --build
```

Open [Quartermaster](http://localhost:8080), then choose **Explore a sample business**. Lumen is fictional. Inspect the audit evidence, open the investor deck decision, record your gut call, then move monthly volume from one to three. Advance the sample clock to see a fictional launch change the comparison.

To work without Docker, follow the [development quickstart](infra/DEPLOY.md). To try a private audit, upload a CSV with transaction date, merchant and amount columns. The [export guide](docs/recruiting.md) describes the inputs.

## Reproduce the evidence

```sh
make sample
make check
make evals
PYTHONPATH=packages/engine uv run python -m qm.replay study/private/anonymous-input.json
uv run python study/analyse.py study/raw.csv
```

The public catalogue is available as [JSON](https://quartermaster-ledger.onrender.com/api/catalogue) and [CSV](https://quartermaster-ledger.onrender.com/api/catalogue.csv). The read-only MCP transport is `PYTHONPATH=packages/engine uv run python -m services.api.mcp`. The refresh command `PYTHONPATH=packages/engine uv run python -m qm.catalogue_cli --tool gamma` writes source-review proposals under `.catalogue-cache/`. Catalogue metadata and factual values are available under CC BY 4.0. Third-party quoted source text remains subject to its publisher’s terms.

## Evidence and submission

- [Challenge brief](docs/brief.md), [architecture](docs/architecture.md), [free-stack ADR](docs/adr/0001-free-stack.md) and [deployment](infra/DEPLOY.md)
- [Runtime AI disclosure](docs/ai-disclosure.md), [AI-assisted building](docs/ai-assisted-building.md), [responsible AI](docs/responsible-ai.md) and [human judgment](docs/human-judgment.md)
- [Latest evals](evals/reports/latest.md), [replay report](docs/replay-report.md), [time-saved report](docs/time-saved-report.md), [study protocol](study/protocol.md) and [study timer](study/timer.html)
- [Devpost copy](docs/devpost.md), [video script](docs/video-script.md) and [recruiting material](docs/recruiting.md)

The current evidence is a local demo and synthetic evaluation. Real replay and time saved require consented participants. See the [gate report](docs/gate-report.md).
