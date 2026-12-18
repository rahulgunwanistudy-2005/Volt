# Founder self-study: being participant #1

The brief asks for replay results from real founders and a measured time saving. The builder is also a founder with real AI subscriptions, so the first participant can be the builder. Report it as one self-administered participant, never as a sample.

## 1. Replay your own statement (about 10 minutes)

1. Download 12 months of card or bank transactions as CSV. Most providers offer “Export transactions” on the statement page.
2. Open the Replay page (`/replay/`), upload the file and leave the cutoff empty (120 days before your last row).
3. In “What happened after”, check every row. Change “stopped” to “unrelated” if a charge stopped for another reason, such as a new card. Add a few words on why you dropped or changed each tool.
4. Press “Confirm outcomes and rescore”. Note the hit rate, hits, false alarms and misses, and the names of missed tools.
5. Send those counts and tool names to be added to the [replay report](replay-report.md). Amounts and other rows stay with you.

Nothing is stored by the replay. The file is scored in memory and discarded.

## 2. Time yourself on real decisions (about an hour)

1. Write down four tool decisions you actually face, for example “keep Cursor or GitHub Copilot” or “is a deck tool worth paying for”.
2. Alternate methods: decisions one and three the usual way (pricing pages, search, notes), decisions two and four with Volt.
3. Open [the study timer](../study/timer.html). Start it when you begin a decision. Stop it when you have written down your choice, the strongest argument against it and one fact that would change your mind.
4. Export the CSV from the timer and save it as `study/raw.csv`.
5. Ask one friend to score your four written decisions without knowing which method produced which: evidence fidelity, options covered and clarity, from 0 to 2 each. Add the totals to the `quality` column.
6. Run `uv run python study/analyse.py study/raw.csv` to produce the median minutes saved and the quality difference.

## What to claim

- One participant, self-administered, so order and expectation effects are likely. Say so.
- The replay covers what the audit flags (overlaps and idle tools), not every card recommendation.
- One or two founder friends running step 1 makes the evidence much stronger and takes them ten minutes each.
