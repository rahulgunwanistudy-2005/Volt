"""Review hosted-model fact proposals before they enter the public catalogue.

A proposal is accepted only when, in the saved page snapshot:
- its quote appears verbatim and passed the crawl gate (checked again here);
- for a price or limit field, the plan named in the field appears in the same block of text as the quote;
- for a data-policy field, the quote talks about training or data use.
A price that moves more than 50% from the current fact for the same field is held for a person to check.
Everything else is listed as rejected, with the reason.
"""

import argparse
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .catalogue import FACTS, ROOT
from .crawl import ProposedFact, Snapshot, accepted_fact

FACTS_PATH = ROOT / "data/catalogue/facts.json"


def number(value: str) -> Decimal | None:
    found = re.search(r"\d+(?:\.\d+)?", value.replace(",", ""))
    try:
        return Decimal(found.group(0)) if found else None
    except InvalidOperation:
        return None


def review(proposal: dict[str, str], page: str) -> tuple[str, str]:
    field, value, quote = proposal["field"], proposal["value"], proposal["quote"]
    try:
        gated = accepted_fact(ProposedFact(field=field, value=value, quote=quote), page)
    except ValueError:
        return "rejected", "field or value outside the allowed schema"
    if not gated:
        return "rejected", "quote gate"
    block = next((line for line in page.split("\n") if quote in line), "")
    if field.startswith(("monthly_price_", "limit_")):
        plan = field.split("_", 2)[-1].replace("_", " ")
        if plan and plan.casefold() not in block.casefold():
            return "rejected", f"plan '{plan}' not in the quoted block"
    if field.startswith("data_policy"):
        if not re.search(r"\btrain", quote, re.IGNORECASE):
            return "rejected", "policy quote does not say whether data trains models"
        if any(f.tool == proposal["tool"] and f.field.startswith("data_policy") for f in FACTS):
            return "rejected", "tool already has a cited data policy"
    if field.startswith("feature_") and not re.search(r"\d|unlimited|included|trial|per (user|seat|member|month)",
                                                         quote, re.IGNORECASE):
        return "rejected", "feature claim has nothing checkable"
    if len(quote) < 12 or quote.casefold() == value.casefold() and len(quote.split()) < 3:
        return "rejected", "quote too short to stand on its own"
    current = next((f for f in FACTS if f.tool == proposal["tool"] and f.field == field), None)
    if current and field.startswith("monthly_price_"):
        before, after = number(current.value), number(value)
        if before and after and abs(after - before) / before > Decimal("0.5"):
            return "held", f"price moved from {current.value} to {value}"
    if current and current.value == value:
        return "rejected", "already in the catalogue"
    return "accepted", "plan and quote match the page block"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cache", type=Path, nargs="?", default=Path(".catalogue-cache"))
    parser.add_argument("--apply", action="store_true", help="Append accepted facts to data/catalogue/facts.json")
    args = parser.parse_args()
    proposals: dict[str, list[dict[str, str]]] = json.loads((args.cache / "proposals.json").read_text())
    decisions: list[dict[str, str]] = []
    for tool, items in proposals.items():
        snapshot = args.cache / f"{tool}.json"
        if not snapshot.is_file():
            continue
        page = Snapshot.model_validate_json(snapshot.read_text()).text
        for item in items:
            status, reason = review(item, page)
            decisions.append({**item, "status": status, "reason": reason})
    (args.cache / "review.json").write_text(json.dumps(decisions, indent=2) + "\n")
    for status in ("accepted", "held", "rejected"):
        print(status, sum(row["status"] == status for row in decisions))
    if args.apply:
        facts = json.loads(FACTS_PATH.read_text())
        known = {(row["tool"], row["field"]) for row in facts}
        for row in decisions:
            if row["status"] == "accepted" and (row["tool"], row["field"]) not in known:
                facts.append({**{key: row[key] for key in ("tool", "field", "value", "quote", "url", "retrieved",
                                                           "refresh_days")}, "method": "model + review"})
                known.add((row["tool"], row["field"]))
        FACTS_PATH.write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
