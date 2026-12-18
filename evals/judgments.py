"""E6: calibration of typed judgments on labelled catalogue questions.

Questions come from the curated catalogue, so every label is known. The model only sees the tool
name and its official pricing URL. Run with a local Ollama model:

    OLLAMA_ENABLED=1 PYTHONPATH=packages/engine:. python -m evals.judgments --sample

`--sample` calls the model and caches every vote in evals/datasets/judgment-votes.json.
Without it, the report is rebuilt from that cache so `make evals` stays offline.
"""

import argparse
import asyncio
import hashlib
import json
import time
from collections import Counter
from pathlib import Path
from random import Random

from qm.catalogue import TOOLS
from qm.judgments import Labelled, Question, decide_votes, fit_isotonic, reliability, votes
from qm.llm import Gateway, NeedsReview, Provider

VOTES = Path("evals/datasets/judgment-votes.json")
REPORT = Path("evals/reports/calibration.json")
MODEL = "qwen2.5:3b"


def questions() -> list[dict[str, object]]:
    rng = Random(20261219)
    jobs = sorted({tool.job for tool in TOOLS.values()})
    rows: list[dict[str, object]] = []
    for tool in sorted(TOOLS.values(), key=lambda item: item.id):
        evidence = f"Tool: {tool.name}. Official pricing page: {tool.url}"
        options = [tool.job, *rng.sample([job for job in jobs if job != tool.job], 3)]
        rng.shuffle(options)
        rows.append({"tool": tool.id, "evidence": evidence, "truth": tool.job, "question": Question(
            prompt=f"Which job does {tool.name} mainly serve for a small startup?", kind="choice",
            labels=options).model_dump()})
        rows.append({"tool": tool.id, "evidence": evidence, "truth": "yes", "question": Question(
            prompt=f"Is {tool.name} mainly a tool for {tool.job.lower()}?", kind="boolean",
            labels=["yes", "no"]).model_dump()})
        wrong = rng.choice([job for job in jobs if job != tool.job])
        rows.append({"tool": tool.id, "evidence": evidence, "truth": "no", "question": Question(
            prompt=f"Is {tool.name} mainly a tool for {wrong.lower()}?", kind="boolean",
            labels=["yes", "no"]).model_dump()})
    return rows[:200] if len(rows) >= 200 else rows


def split(tool: str) -> str:
    """Split by tool so no tool appears in both the fitting and the reported set."""
    return "dev" if int(hashlib.sha256(tool.encode()).hexdigest(), 16) % 2 == 0 else "holdout"


async def sample(rows: list[dict[str, object]], model: str = MODEL) -> dict[str, object]:
    gateway = Gateway()
    gateway.providers = [Provider("Ollama", model, "http://127.0.0.1:11434/v1", "ollama", 100000, 100000,
                                  local=True)]
    began = time.perf_counter()
    results = []
    for index, row in enumerate(rows):
        question = Question.model_validate(row["question"])
        try:
            tally = await votes(gateway, question, str(row["evidence"]))
        except NeedsReview:
            tally = Counter({"<unavailable>": 5})
        results.append({**row, "votes": dict(tally)})
        if index % 20 == 0:
            print(f"{index + 1}/{len(rows)}", flush=True)
    return {"model": model, "provider": "Ollama (local)", "samples_per_question": 5, "temperature": 0.5,
            "calls": len(rows) * 5, "seconds": round(time.perf_counter() - began, 1), "rows": results}


def report(data: dict[str, object]) -> dict[str, object]:
    rows = data["rows"]
    assert isinstance(rows, list)
    scored: dict[str, list[Labelled]] = {"dev": [], "holdout": []}
    abstained = {"dev": 0, "holdout": 0}
    for row in rows:
        question = Question.model_validate(row["question"])
        tally = Counter(row["votes"])
        part = split(row["tool"])
        try:
            decide_votes(question, tally)
        except NeedsReview:
            abstained[part] += 1
        winner, count = tally.most_common(1)[0]
        scored[part].append(Labelled(probability=count / 5, correct=winner == row["truth"]))
    calibration = fit_isotonic(scored["dev"])
    holdout = scored["holdout"]
    corrected = [Labelled(probability=calibration.calibrated(row.probability), correct=row.correct) for row in holdout]
    before, ece_before = reliability(holdout)
    after, ece_after = reliability(corrected)
    return {
        "model": data["model"], "provider": data["provider"], "calls": data["calls"], "seconds": data["seconds"],
        "questions": len(rows), "dev": len(scored["dev"]), "holdout": len(holdout),
        "accuracy": sum(row.correct for row in holdout) / len(holdout),
        "abstention_rate": abstained["holdout"] / len(holdout),
        "ece_before": ece_before, "ece_after": ece_after, "before": before, "after": after,
        "mapping": calibration.model_dump(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="Call the local model and refresh the vote cache")
    parser.add_argument("--model", default=MODEL, help="Local Ollama model for a comparison run")
    args = parser.parse_args()
    votes_path, report_path = VOTES, REPORT
    if args.model != MODEL:
        suffix = args.model.replace(":", "-").replace("/", "-")
        votes_path = VOTES.with_name(f"judgment-votes-{suffix}.json")
        report_path = REPORT.with_name(f"calibration-{suffix}.json")
    if args.sample:
        votes_path.parent.mkdir(parents=True, exist_ok=True)
        votes_path.write_text(json.dumps(asyncio.run(sample(questions(), args.model)), indent=1) + "\n")
    if not votes_path.exists():
        raise SystemExit("No cached votes. Run with --sample and a local Ollama model.")
    result = report(json.loads(votes_path.read_text()))
    report_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("questions", "accuracy", "ece_before", "ece_after")}))


if __name__ == "__main__":
    main()
