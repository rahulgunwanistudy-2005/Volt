"""Calculate paired task duration and blind-rater differences from study rows."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median


def analyse(path: Path) -> dict:
    participants: set[str] = set()
    runs = defaultdict(dict)
    with path.open() as handle:
        for row in csv.DictReader(handle):
            participant, task, method = row["participant"], row["task"], row["method"]
            participants.add(participant)
            if method not in ("usual", "quartermaster") or method in runs[(participant, task)]:
                raise ValueError(f"Invalid or duplicate run: {participant}/{task}/{method}")
            runs[(participant, task)][method] = row
    time_differences = []
    quality_differences = []
    for methods in runs.values():
        if len(methods) != 2:
            continue
        before, after = methods["usual"], methods["quartermaster"]
        time_differences.append((float(before["seconds"]) - float(after["seconds"])) / 60)
        if before["quality"] and after["quality"]:
            quality_differences.append(int(after["quality"]) - int(before["quality"]))
    return {"participants": len(participants), "paired_tasks": len(time_differences),
            "median_minutes_saved": median(time_differences) if time_differences else None,
            "range_minutes_saved": [min(time_differences), max(time_differences)] if time_differences else None,
            "median_quality_difference": median(quality_differences) if quality_differences else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default="study/raw.csv", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyse(args.csv), indent=2))
