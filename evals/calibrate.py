"""Fit on labelled development answers and report calibration on held-out answers."""

import argparse
import json
from pathlib import Path

from pydantic import TypeAdapter
from qm.judgments import Labelled, fit_isotonic, reliability


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dev", type=Path, help="JSON list of {probability, correct} development answers")
    parser.add_argument("holdout", type=Path, help="Separate JSON list of evaluation answers")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.dev.resolve() == args.holdout.resolve():
        parser.error("Choose separate development and holdout files.")
    reader = TypeAdapter(list[Labelled])
    dev = reader.validate_json(args.dev.read_text())
    holdout = reader.validate_json(args.holdout.read_text())
    calibration = fit_isotonic(dev)
    corrected = [Labelled(probability=calibration.calibrated(row.probability), correct=row.correct)
                 for row in holdout]
    before, ece_before = reliability(holdout)
    after, ece_after = reliability(corrected)
    args.output.write_text(json.dumps({"count": len(holdout), "ece_before": ece_before, "ece_after": ece_after,
                                      "before": before, "after": after, "mapping": calibration.model_dump()},
                                     indent=2) + "\n")


if __name__ == "__main__":
    main()
