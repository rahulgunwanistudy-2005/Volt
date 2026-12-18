# Visual QA

`tests/browser.py` drives the built app through the API and writes the screenshots here: landing, stack audit, decision card and trust at 1440 and 390 px, light and dark. The decision captures show the deck card after the tasks slider moves from one to three and the recommendation flips to Better. `tests/demo_gif.py` records `demo.gif` from the same build.

```sh
cd apps/web && npm run build && cd ../..
PYTHONPATH=packages/engine QM_PUBLIC_DIR=apps/web/build uv run uvicorn services.api.main:app --port 8027
QM_BROWSER_CHANNEL=chrome uv run python tests/browser.py
```

Fixes made during the 2026-12-19 review: the decision index and Monday brief revealed each answer before the gut call; the best case for the loser argued for an option that tied the winner; the five-option table was unreadable at 390 px and now stacks; the audit counted monthly charges as upcoming renewals and now counts annual plans only; a chart tick read “-$0”.

Lighthouse 12.8.2, mobile defaults, local production build served by FastAPI, 2026-12-19:

| Screen | Performance | Accessibility | Best practices |
| --- | ---: | ---: | ---: |
| Landing | 96 | 100 after a heading-order fix (98 before) | 100 |
| Stack audit | 95 | 100 | 100 |

Performance was 85 and 87 until the API started gzipping responses. The five-second comprehension test still needs a human participant.

The UX pass on 2026-12-19 added a “Needs you this week” row on Today, possible savings at the top of the audit, a setup tracker for real workspaces, a table of what each card figure rests on, and a three-step explanation on the landing page. Replay moved to the footer and Trust; Stack became Subscriptions.
