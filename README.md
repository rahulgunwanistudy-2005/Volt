# Volt

Volt audits a founder’s AI subscriptions and works out, task by task, whether a tool, a cheaper one, one already paid for, or doing it by hand is worth it. Every figure shows its working, and the founder makes every call. It never buys, cancels or messages anyone, and it takes no affiliate money.

![Volt demo: stack audit, then the deck decision flipping at break-even](design/qa/demo.gif)

## Try it

[Open the free public preview](https://quartermaster-ledger.onrender.com/). The first request may wake the service.

```sh
docker compose up --build
```

Open [Volt](http://localhost:8080), then choose **Explore a sample business**. Lumen is fictional. Open the meeting-notes overlap to see its statement rows, then **Open today’s decisions**. On the investor deck, make your gut call, then slide tasks a month from one to three and watch the recommendation flip at break-even. Reset your numbers, reject the recommendation with a reason, then **Advance a week** to see a fictional launch reach the Monday brief. For a small retailer, choose **See a clothing shop going online** on the landing page: Mira's Cloth House is a fictional shop modelled on the problem that inspired Volt.

To work without Docker, follow the [development quickstart](infra/DEPLOY.md). To try a private audit, upload a CSV with transaction date, merchant and amount columns. The [export guide](docs/recruiting.md) describes the inputs.

## Reproduce the evidence

```sh
make sample
make check
make evals
PYTHONPATH=packages/engine:. uv run python -m evals.judgments --sample   # E6, needs local Ollama with qwen2.5:3b
PYTHONPATH=packages/engine uv run python -m qm.replay study/private/anonymous-input.json
uv run python study/analyse.py study/raw.csv
```

The public catalogue is available as [JSON](https://quartermaster-ledger.onrender.com/api/catalogue) and [CSV](https://quartermaster-ledger.onrender.com/api/catalogue.csv). The read-only MCP transport is `PYTHONPATH=packages/engine uv run python -m services.api.mcp`. The refresh command `PYTHONPATH=packages/engine uv run python -m qm.catalogue_cli --tool gamma` writes source-review proposals under `.catalogue-cache/`. Catalogue metadata and factual values are available under CC BY 4.0. Third-party quoted source text remains subject to its publisher’s terms.

## Evidence and submission

- [Challenge brief](docs/brief.md), [architecture](docs/architecture.md), [free-stack ADR](docs/adr/0001-free-stack.md) and [deployment](infra/DEPLOY.md)
- [Runtime AI disclosure](docs/ai-disclosure.md), [AI-assisted building](docs/ai-assisted-building.md), [responsible AI](docs/responsible-ai.md) and [human judgment](docs/human-judgment.md)
- [Design decision](design/DECISION.md) and [visual QA](design/qa/README.md)
- [Founder self-study guide](docs/founder-self-study.md)
- [Latest evals](evals/reports/latest.md), [calibration data](evals/reports/calibration.json), [replay report](docs/replay-report.md), [time-saved report](docs/time-saved-report.md), [study protocol](study/protocol.md) and [study timer](study/timer.html)
- [Devpost copy](docs/devpost.md), [video script](docs/video-script.md) and [recruiting material](docs/recruiting.md)

The current evidence is a local demo and synthetic evaluation. Real replay and time saved require consented participants. See the [gate report](docs/gate-report.md).
