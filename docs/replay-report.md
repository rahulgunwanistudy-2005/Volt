# Replay report

Consented founders enrolled: **0**. Hit rate, false alarms, misses and per-founder results are unavailable.

The replay CLI accepts a coded participant, consent flag, cutoff, follow-up end date, dated workflow snapshots and coded actions. It takes the latest snapshot at or before cutoff. It runs the same decision engine on those inputs and compares positive non-Keep recommendations with observed actions after the cutoff. A hit agrees on workflow and action class. A false alarm is an unmatched recommendation. A miss is an unmatched observed workflow/action pair. The same observed workflow/action pair counts once.

Review false alarms with founders. A recommendation can be reasonable even when adoption is delayed. Keep action timing and founder explanations in the anonymised notes so that the report reflects this distinction. See [recruiting and consent](recruiting.md).
