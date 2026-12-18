# Quartermaster

## Inspiration

A founder pays for several tools that can do the same job. Comparing their pricing pages misses the business-specific questions that matter: who will use the tool, how much time will it save, and what will the team sacrifice to switch?

## What it does

Quartermaster audits a card statement and recommends how to handle a recurring workflow. Each comparison shows Keep, By hand, Cheaper, Better and Consolidate. The founder enters a gut call, challenges the assumptions, sees the best available alternative and records the final choice. Every item in the stack audit points back to statement evidence.

## How we built it

A FastAPI engine parses statements, usage exports and calendars. It uses deterministic arithmetic for recommendations. Svelte renders the decision ledger with browser-side what-if sliders. Optional local Qwen2.5 picks from verified claims. Free hosted providers can propose public catalogue facts for human review.

## Challenges

A charge proves that something appeared on a statement. It takes usage evidence or a founder’s confirmation to infer waste. We preserved those distinctions and made workflow assumptions editable. We also found that a tool can be cheaper and faster while still failing the founder’s quality bar.

## Accomplishments and lessons

The fictional Lumen sample computes a monthly spend estimate of $402.00 and a $94.00 monthly advantage for consolidating meeting notes. The investor deck stays manual at the initial volume, then the preferred option flips at three decks per month. These are scenario results. [Evaluation report](../evals/reports/latest.md)

## What’s next

Collect consented replay and time-study evidence. Expand sourced plans and test catalogue changes against real decisions over time.

## AI, source and evidence

[Source](https://github.com/rahulgunwanistudy-2005/QuarterMaster) · [Architecture](architecture.md) · [AI disclosure](ai-disclosure.md) · [Human checkpoints](human-judgment.md) · [Responsible AI](responsible-ai.md) · [Time-saved report](time-saved-report.md)

Try the [public judging preview](https://quartermaster-ledger.onrender.com/). The free instance may need to wake up. The public video link requires upload.
