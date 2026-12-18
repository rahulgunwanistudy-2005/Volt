"""Offline, reproducible evaluations. Real-study gates are reported separately."""

import json
import subprocess
import sys
import time
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from qm.catalogue import FACTS, TOOLS, clean_link
from qm.decide import net_value, score
from qm.ingest import Line, audit, merchant_match, read_statement
from qm.sample import START, statement, workflow
from qm.workspace import Workspace, view

from evals.judgments import REPORT, VOTES, report


def ratio(hit: int, count: int) -> str:
    return f"{hit}/{count} ({hit / count:.1%})"


def cadence_eval() -> str:
    good = 0
    expected: dict[str, str] = {"OTTER AI": "monthly", "CANVA": "annual", "NOTION LABS": "single",
                                "OPENAI API": "variable"}
    for index in range(30):
        today = START - timedelta(days=index)
        inputs = (
            ("OTTER AI", [89, 60, 30, 0], [29, 29, 29, 29]),
            ("CANVA", [365, 0], [180, 180]),
            ("NOTION LABS", [1], [12]),
            ("OPENAI API", [90, 60, 30, 0], [18, 30, 44, 78]),
        )
        lines = [
            Line(row=2, date=today - timedelta(days=offset), descriptor=merchant, amount=Decimal(price))
            for merchant, offsets, costs in inputs for offset, price in zip(offsets, costs, strict=True)
        ]
        good += sum(expected[item.lines[0].descriptor] == item.cadence for item in audit(lines, today).charges)
    return ratio(good, 30 * len(expected))


def descriptor_eval() -> str:
    variants = [
        ("FATHOM VIDEO", "fathom"), ("OTTER AI", "otter"), ("CANVA PRO", "canva"),
        ("NOTION LABS", "notion"), ("GOOGLE WORKSPACE", "workspace"), ("GITHUB COPILOT", "copilot"),
        ("LOOM ATLASSIAN", "loom"), ("GRAMMARLY INC", "grammarly"), ("OPENAI API", "openai"),
        ("CALENDLY", "calendly"),
    ]
    templates: list[str] = []
    for index in range(10):
        templates.extend([f"Card * {{}} #{index}", f"POS/{{}}/ INTL {index}", f"{{}} #{index}"])
    count = sum(merchant_match(template.format(descriptor))[0] == expected
                for template in templates for descriptor, expected in variants)
    return ratio(count, len(templates) * len(variants))


def main() -> None:
    test = subprocess.run([sys.executable, "-m", "pytest", "-q"], check=True, text=True, capture_output=True)
    suite = next(line for line in test.stdout.splitlines() if "passed" in line and " in " in line)
    sample = view(Workspace(sample=True), START)
    repeat = sum(view(Workspace(sample=True), START).model_dump_json() == sample.model_dump_json() for _ in range(5))
    quotes = sum(bool(fact.quote and clean_link(str(fact.url)) and fact.retrieved) for fact in FACTS)
    exact = sum(
        net_value(Decimal(minutes) / 60, Decimal(60), Decimal(30), Decimal(0), Decimal(240), 3)
        == Decimal(minutes - 110) for minutes in range(0, 300, 3)
    )
    base = workflow(START)[1]
    comparisons = [
        score(base.model_copy(update={"volume": quantity, "hourly": Decimal(rate)}))
        for quantity in range(20) for rate in range(10, 110, 10)
    ]
    # Audit explanations are composed only from the typed card inputs.
    grounded = sum(str(card.step.volume) in card.explanation[1] and
                   str(card.winner.hours_saved) in card.explanation[1] for card in comparisons)

    rows = statement(START)
    header = "Date,Description,Amount,Currency\n"
    large = header + "\n".join(
        f"{row.date},{row.descriptor},{row.amount},{row.currency}" for row in (rows * 20)[:2000]
    )
    began = time.perf_counter()
    audit(read_statement(large.encode()), START)
    seconds = time.perf_counter() - began

    calibration = calibration_row()
    rows = [
        ("E1", cadence_eval(), "Cadence labels on 30 date-shifted synthetic statements. Consented real statements pending."),
        ("E2", descriptor_eval(), "Alias variants with synthetic processor prefixes and suffixes. Real-world fuzzy matches unmeasured."),
        ("E3", f"{ratio(quotes, len(FACTS))} provenance coverage",
         (f"{len(TOOLS)} catalogue tools; {sum(f.method == 'manual' for f in FACTS)} facts transcribed by hand and "
         f"{sum(f.method != 'manual' for f in FACTS)} extracted by free models, then checked for verbatim quote and plan. "
         "Independent 150-fact audit pending.")),
        ("E4", f"{ratio(exact, 100)} exact arithmetic cases", "Formula grid plus pytest, including exact break-even ties and monotonicity."),
        ("E5", f"{ratio(grounded, len(comparisons))} templated outputs inspected",
         "No generated explanation enters the comparison. The hosted model path emits fact proposals for review."),
        ("E6", *calibration),
        ("E7", *injection_row()),
        ("E8", "Pending", "No independent operator reviews."),
        ("E9", "Pending", "No consented founder replay runs."),
        ("E10", "Regression tests pass", "Affiliate URLs, private model calls, cross-site actions, workspace isolation and deletion."),
        ("E11", f"{repeat}/5 identical", "Uncached deterministic fictional runs."),
        ("E12", *cost_row()),
    ]
    table = "\n".join(f"| {key} | {result} | {scope} |" for key, result, scope in rows)
    answer = f"""# Volt evaluation report

The sample data and locally generated cases are fictional. Real-world gates remain open.

| ID | Result | Scope |
| --- | --- | --- |
{table}

Local parser and audit wall time for 2,000 synthetic rows: **{seconds:.3f} s**. This timing excludes browser and network transport.

Test suite: `{suite}`.
"""
    Path("evals/reports").mkdir(parents=True, exist_ok=True)
    Path("evals/reports/latest.md").write_text(answer)
    Path("evals/reports/latest.json").write_text(json.dumps({
        "generated": START.isoformat(), "tests": suite, "audit_seconds_2000_rows": round(seconds, 3),
        "evals": [{"id": key, "result": result, "scope": scope} for key, result, scope in rows],
    }, indent=2) + "\n")
    print(answer)


def calibration_row() -> tuple[str, str]:
    if not VOTES.exists():
        return "Pending", "No cached judgment votes. Run `python -m evals.judgments --sample` with local Ollama."
    result = report(json.loads(VOTES.read_text()))
    REPORT.write_text(json.dumps(result, indent=2) + "\n")
    return (f"ECE {result['ece_before']:.3f} before, {result['ece_after']:.3f} after calibration",
            (f"{result['questions']} labelled catalogue questions, {result['model']} with 5 votes each, "
             f"isotonic fit on {result['dev']} and reported on {result['holdout']} held out by tool. "
             f"Held-out accuracy {result['accuracy']:.1%}."))


HOSTED = Path("evals/reports/hosted-calls.json")


def summarise_hosted(calls: list[dict[str, object]], tools: int) -> dict[str, object]:
    """Disclosure numbers for one catalogue refresh, from the gateway's own call log."""
    by_model: dict[str, dict[str, int]] = {}
    for call in calls:
        if call.get("cache_hit"):
            continue
        row = by_model.setdefault(str(call["model"]), {"attempts": 0, "ok": 0, "input_tokens": 0, "output_tokens": 0})
        row["attempts"] += 1
        row["ok"] += call["status"] == "ok"
        row["input_tokens"] += int(call.get("input_tokens") or 0)
        row["output_tokens"] += int(call.get("output_tokens") or 0)
    attempts = sum(row["attempts"] for row in by_model.values())
    tokens = sum(row["input_tokens"] + row["output_tokens"] for row in by_model.values())
    return {"tools": tools, "attempts": attempts, "tokens": tokens, "by_model": by_model,
            "attempts_per_tool": round(attempts / tools, 2) if tools else None}


def cost_row() -> tuple[str, str]:
    sample = "0 model calls per sample card and per weekly run; cards and triggers are computed in code"
    if not HOSTED.exists():
        return sample, "No hosted catalogue refresh recorded."
    data = json.loads(HOSTED.read_text())
    return ((f"{sample}. Catalogue refresh: {data['attempts']} hosted attempts, {data['tokens']:,} tokens for "
            f"{data['tools']} tools"), ("Measured from the gateway call log. Free tiers only, no credits bought. "
            "E6 used 1,000 local calls."))


def injection_row() -> tuple[str, str]:
    from evals.injection import run as injection
    changed, total = injection()
    return (f"{total - changed}/{total} unchanged", ("Descriptors and crawled page text carrying instructions. "
            "Compared against the same inputs without the instruction."))


if __name__ == "__main__":
    main()
