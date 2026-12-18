"""Refresh snapshots and write proposed changes for source review."""

import argparse
import asyncio
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

import httpx

from .catalogue import TOOLS
from .clock import SystemClock
from .crawl import AGENT, CrawlFailure, Snapshot, extract, fetch_page
from .llm import Gateway


async def run(output: Path, only: str | None, today: date, delay: float = 0) -> None:
    output.mkdir(exist_ok=True, parents=True)
    gateway = Gateway()
    proposed: dict[str, list[dict[str, str]]] = defaultdict(list)
    results: dict[str, dict[str, str | bool | int]] = {}
    selected = [TOOLS[only]] if only else list(TOOLS.values())
    async with httpx.AsyncClient(headers={"User-Agent": AGENT}, timeout=12) as client:
        for tool in selected:
            target = output / f"{tool.id}.json"
            previous = Snapshot.model_validate_json(target.read_text()) if target.is_file() else None
            try:
                current = await fetch_page(client, tool, previous)
            except CrawlFailure as exc:
                results[tool.id] = {"status": "unverified", "reason": str(exc)}
                continue
            differences = previous is not None and previous.digest != current.digest
            target.write_text(current.model_dump_json(indent=2))
            candidates = await extract(gateway, tool, current, today)
            proposed[tool.id] = [fact.model_dump(mode="json") for fact in candidates]
            results[tool.id] = {"status": "review required", "text_changed": differences,
                                "candidate_facts": len(candidates)}
            await asyncio.sleep(delay)
    (output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    (output / "proposals.json").write_text(json.dumps(proposed, indent=2) + "\n")
    (output / "calls.json").write_text(json.dumps(gateway.calls, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".catalogue-cache"))
    parser.add_argument("--tool", choices=list(TOOLS))
    parser.add_argument("--delay", type=float, default=8.0, help="Seconds between tools, to stay inside free limits")
    args = parser.parse_args()
    asyncio.run(run(args.output, args.tool, SystemClock().today(), args.delay))


if __name__ == "__main__":
    main()
