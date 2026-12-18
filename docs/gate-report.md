# Gate report · 2026-12-19

**Status.** Submittable build on `main`, CI green (lint, strict types, 81 Python tests, Svelte checks, Vitest, production build, evals, four responsive browser flows plus an upload flow, secret scan).

## Evidence

- Product renamed to Volt ([ADR 0003](adr/0003-rename-to-volt.md)). Web app rebuilt as routed screens from a Dribbble reference ([design decision](../design/DECISION.md), [QA captures](../design/qa)).
- Catalogue: 68 tools across all ten jobs, each pricing URL fetched on 2026-12-19; 27 verbatim, dated facts.
- E6: 200 labelled questions on local qwen2.5:3b. ECE 0.423 before, 0.055 after isotonic calibration; held-out accuracy 56%. Shown on the Trust screen.
- E7: 40 of 40 injected descriptors and pages leave results unchanged, after fixing two real gaps the corpus exposed.
- CI had failed on every push because `actions/checkout` cannot fetch SHA-256 commit IDs. Both jobs now fetch the ref with plain git.
- Trigger engine with all nine trigger kinds from the brief plus outcome checks, scored by value × confidence × urgency and tested (81 Python tests).
- UX pass: weekly priorities on Today, possible savings in the audit, setup tracker, figure provenance on cards. Lighthouse 96/100/100 on the landing page.
- [Full evaluation report](../evals/reports/latest.md).

## Open gates

- Needs people: 3 to 5 consented founders for replay (E9), 6 study participants for the time-saved study, 3 operators for blind card review (E8), a five-second comprehension test, the narrated video and the Devpost submission.
- Needs a run: an independent 150-fact audit (E3). The Postgres model stores each workspace as one JSONB aggregate rather than the 30 tables in the brief ([ADR 0002](adr/0002-delivery.md)).
- The qwen2.5:7b comparison for E6 timed out under the gateway's 15-second limit and was not recorded.
- Devpost lists conflicting closing times. The official rules use 17:00 Paris time. [Rules](https://ai-agents-founders-hetic-26.devpost.com/rules)
