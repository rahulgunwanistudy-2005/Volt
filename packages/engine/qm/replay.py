"""Compare an as-of workflow snapshot with consented, later founder actions."""

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .decide import Card, Kind, Step, score


class SnapshotStep(BaseModel):
    observed: date
    step: Step


class ObservedAction(BaseModel):
    workflow: str
    date: date
    action: Kind
    note: str = Field(max_length=300)


class ReplayInput(BaseModel):
    participant: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    consented: bool
    cutoff: date
    through: date
    snapshots: list[SnapshotStep]
    observed: list[ObservedAction]


def run_replay(data: ReplayInput) -> dict[str, object]:
    if not data.consented or data.through <= data.cutoff:
        raise ValueError("Replay requires consent and a follow-up window after the historical cutoff.")
    steps = {}
    for item in sorted(data.snapshots, key=lambda row: row.observed):
        if item.observed <= data.cutoff:
            steps[item.step.id] = item.step
    observations: dict[tuple[str, Kind], list[ObservedAction]] = {}
    for outcome in data.observed:
        if data.cutoff < outcome.date <= data.through:
            observations.setdefault((outcome.workflow, outcome.action), []).append(outcome)
    predictions: dict[tuple[str, Kind], Card] = {}
    for step in steps.values():
        card = score(step)
        if not card.winner.blocked and card.winner.kind != "Keep" and (card.winner.value or 0) > 0:
            predictions[(step.id, card.winner.kind)] = card
    notes: list[dict[str, str]] = []
    for key in sorted(predictions.keys() | observations.keys()):
        status: Literal["hit", "false_alarm", "miss"]
        status = "hit" if key in predictions and key in observations else (
            "false_alarm" if key in predictions else "miss"
        )
        prediction = predictions.get(key)
        evidence = " / ".join(e.note for e in observations.get(key, []))
        notes.append({"workflow": key[0], "action": key[1], "result": status,
                      "prediction": prediction.explanation[0] if prediction else "", "observed_note": evidence})
    hits = sum(row["result"] == "hit" for row in notes)
    return {"participant": data.participant, "cutoff": data.cutoff.isoformat(), "through": data.through.isoformat(),
            "hits": hits, "false_alarms": len(predictions) - hits, "misses": len(observations) - hits,
            "hit_rate": hits / len(predictions) if predictions else None, "cards": notes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    data = ReplayInput.model_validate_json(args.input.read_text())
    print(json.dumps(run_replay(data), indent=2))


if __name__ == "__main__":
    main()
