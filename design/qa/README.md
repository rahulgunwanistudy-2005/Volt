# Visual QA

`tests/browser.py` drives the built app through the API and writes the screenshots here: landing, stack audit, decision card and trust at 1440 and 390 px, light and dark. The decision captures show the deck card after the tasks slider moves from one to three and the recommendation flips to Better. `tests/demo_gif.py` records `demo.gif` from the same build.

```sh
cd apps/web && npm run build && cd ../..
PYTHONPATH=packages/engine QM_PUBLIC_DIR=apps/web/build uv run uvicorn services.api.main:app --port 8027
QM_BROWSER_CHANNEL=chrome uv run python tests/browser.py
```

Fixes made during the 2026-12-19 review: the decision index and Monday brief revealed each answer before the gut call; the best case for the loser argued for an option that tied the winner; the five-option table was unreadable at 390 px and now stacks; the audit counted monthly charges as upcoming renewals and now counts annual plans only; a chart tick read “-$0”.

Lighthouse scores recorded on 2026-12-18 (landing 98 performance, 100 accessibility; audit entry 92 and 100) belong to the previous interface and need a fresh run. The five-second comprehension test still needs a human participant.
