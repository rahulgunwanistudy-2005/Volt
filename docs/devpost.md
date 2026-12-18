# Volt

## Inspiration

Volt started with a clothing shop in my city. While I was shaping the idea, I was talking with its owner, who was trying to take the shop online alongside several neighbouring sellers. Each new step brought another tool with a monthly bill: something for product photos, something for listings, something for customer messages. Nobody could say which of them was worth paying for, which overlapped, or which job was cheaper done by hand. The owner has been my first-hand reviewer since.

Comparing pricing pages misses the questions that matter to a small business: how much time will this save us, at our volume, at our quality bar, and what does switching cost? Volt answers those with the owner's own numbers and leaves the decision with them.

## What it does

Volt audits a card statement and recommends how to handle a recurring workflow. Each comparison shows Keep, By hand, Cheaper, Better and Consolidate. The founder enters a gut call, challenges the assumptions, sees the best available alternative and records the final choice. Every item in the stack audit points back to statement evidence, and the audit leads with the monthly savings that acting on its findings could bring. A trigger engine watches for plan limits, renewals, launches, policy changes, idle tools, time creep and flip conditions, scores each by expected monthly value × confidence × urgency, and interrupts only within the founder's weekly budget.

## How we built it

A FastAPI engine parses statements, usage exports and calendars. It uses deterministic arithmetic for recommendations. SvelteKit renders the decision ledger with browser-side what-if sliders and a break-even chart computed from the same formula as the engine. Optional local Qwen2.5 picks from verified claims. Free hosted providers can propose public catalogue facts for human review.

## Challenges

A charge proves that something appeared on a statement. It takes usage evidence or a founder’s confirmation to infer waste. We preserved those distinctions and made workflow assumptions editable. We also found that a tool can be cheaper and faster while still failing the founder’s quality bar. Building the injection corpus exposed two real gaps: a descriptor could carry another tool's name and be silently remapped, and hidden page text reached extraction. Both are fixed and measured in E7.

## Accomplishments and lessons

The fictional Lumen sample computes a monthly spend estimate of $402.00 and a $94.00 monthly advantage for consolidating meeting notes. The investor deck stays manual at the initial volume, then the preferred option flips at three decks per month. These are scenario results. On the evaluation side, calibration brings the local judgment model's expected calibration error from 0.423 to 0.055, and 40 of 40 injected inputs leave results unchanged. [Evaluation report](../evals/reports/latest.md)

## What’s next

Collect consented replay and time-study evidence. Expand sourced plans and test catalogue changes against real decisions over time.

## AI, source and evidence

[Source](https://github.com/rahulgunwanistudy-2005/Volt) · [Architecture](architecture.md) · [AI disclosure](ai-disclosure.md) · [Human checkpoints](human-judgment.md) · [Responsible AI](responsible-ai.md) · [Time-saved report](time-saved-report.md)

Try the [public judging preview](https://quartermaster-ledger.onrender.com/). The free instance may need to wake up. The public video link requires upload.
