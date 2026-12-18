"""Replay the stack audit on a founder's own statement, cut off at a past date.

The months after the cutoff show what really happened: recurring charges that stopped or changed price.
Those inferred outcomes are proposals. The founder confirms or corrects each one (a charge can stop because
a card changed) before it counts. Volt's audit of the months before the cutoff is then scored against them:

- hit: an overlap or idle flag on a tool the founder later dropped or changed
- false alarm: a flag on tools the founder kept
- miss: a tool the founder dropped that no flag covered
"""

import argparse
import csv
import io
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from .ingest import Activity, Line, audit, read_statement

Outcome = Literal["stopped", "changed price", "kept", "unrelated"]


class Observed(BaseModel):
    key: str
    name: str
    outcome: Outcome
    inferred: Outcome
    confirmed: bool
    last_charge: date
    before: Decimal
    after: Decimal | None
    note: str = ""


class Flag(BaseModel):
    kind: str
    title: str
    detail: str
    keys: list[str]
    result: Literal["hit", "false alarm"]


class ReplayResult(BaseModel):
    participant: str
    cutoff: date
    through: date
    statement_rows: int
    hits: int
    false_alarms: int
    misses: int
    hit_rate: float | None
    flags: list[Flag]
    observed: list[Observed]
    missed: list[str]
    unconfirmed: int


def infer(lines: list[Line], cutoff: date, through: date) -> dict[str, tuple[str, Outcome, date, Decimal, Decimal | None]]:
    """What the statement after the cutoff says about each recurring charge active at the cutoff."""
    before = audit(lines, cutoff)
    after_lines = [line for line in lines if cutoff < line.date <= through]
    found: dict[str, tuple[str, Outcome, date, Decimal, Decimal | None]] = {}
    for charge in before.charges:
        if charge.cadence not in ("monthly", "variable"):
            continue
        same = [line for line in after_lines if any(line.descriptor == old.descriptor for old in charge.lines)]
        last_before = charge.lines[-1]
        if not same and (through - last_before.date).days > 45:
            found[charge.key] = (charge.name, "stopped", last_before.date, last_before.amount, None)
            continue
        if same:
            latest = same[-1]
            change = abs(latest.amount - last_before.amount) / last_before.amount if last_before.amount else Decimal(0)
            outcome: Outcome = "changed price" if charge.cadence == "monthly" and change > Decimal("0.1") else "kept"
            found[charge.key] = (charge.name, outcome, latest.date, last_before.amount, latest.amount)
        else:
            found[charge.key] = (charge.name, "kept", last_before.date, last_before.amount, None)
    return found


def replay(lines: list[Line], cutoff: date, through: date | None = None, labels: dict[str, tuple[Outcome, str]] | None = None,
           usage: list[Activity] | None = None, participant: str = "founder") -> ReplayResult:
    through = through or max(line.date for line in lines)
    if through - cutoff < timedelta(days=45):
        raise ValueError("Leave at least 45 days of statement after the cutoff to see what happened.")
    history = [line for line in lines if line.date <= cutoff]
    if not history:
        raise ValueError("The statement has no rows before the cutoff.")
    labels = labels or {}
    flagged = audit(history, cutoff, [u for u in usage or [] if u.at <= cutoff])
    observed: list[Observed] = []
    for key, (name, inferred, last, amount, later) in infer(lines, cutoff, through).items():
        label = labels.get(key.casefold()) or labels.get(name.casefold())
        observed.append(Observed(key=key, name=name, outcome=label[0] if label else inferred, inferred=inferred,
                                 confirmed=label is not None, last_charge=last, before=amount, after=later,
                                 note=label[1] if label else ""))
    acted = {row.key for row in observed if row.outcome in ("stopped", "changed price")}
    flags: list[Flag] = []
    covered: set[str] = set()
    for finding in flagged.findings:
        if finding.kind not in ("Overlap", "Idle"):
            continue
        hit = bool(set(finding.keys) & acted)
        covered |= set(finding.keys)
        flags.append(Flag(kind=finding.kind, title=finding.title, detail=finding.detail, keys=finding.keys,
                          result="hit" if hit else "false alarm"))
    hits = sum(flag.result == "hit" for flag in flags)
    missed = sorted(row.name for row in observed if row.key in acted and row.key not in covered)
    return ReplayResult(participant=participant, cutoff=cutoff, through=through, statement_rows=len(lines), hits=hits,
                        false_alarms=len(flags) - hits, misses=len(missed),
                        hit_rate=hits / len(flags) if flags else None, flags=flags, observed=observed, missed=missed,
                        unconfirmed=sum(not row.confirmed for row in observed if row.outcome != "kept"))


def read_labels(raw: str) -> dict[str, tuple[Outcome, str]]:
    """CSV with merchant (charge key or tool name), outcome and an optional note."""
    allowed = {"stopped", "changed price", "kept", "unrelated"}
    result: dict[str, tuple[Outcome, str]] = {}
    for row in csv.DictReader(io.StringIO(raw)):
        outcome = (row.get("outcome") or "").strip().lower()
        if outcome not in allowed:
            raise ValueError(f"Use one of {sorted(allowed)} for {row.get('merchant')}.")
        label: Outcome = "stopped" if outcome == "stopped" else "changed price" if outcome == "changed price" else (
            "kept" if outcome == "kept" else "unrelated")
        result[(row.get("merchant") or "").strip().casefold()] = (label, (row.get("note") or "").strip())
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("statement", type=Path, help="Card or bank statement CSV with at least six months of rows")
    parser.add_argument("--cutoff", type=date.fromisoformat, help="Past date to replay from (default: 120 days before the last row)")
    parser.add_argument("--labels", type=Path, help="Your confirmed outcomes: merchant,outcome,note")
    parser.add_argument("--participant", default="founder-1")
    args = parser.parse_args()
    lines = read_statement(args.statement.read_bytes())
    cutoff = args.cutoff or max(line.date for line in lines) - timedelta(days=120)
    labels = read_labels(args.labels.read_text()) if args.labels else None
    print(replay(lines, cutoff, labels=labels, participant=args.participant).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
