"""Public catalogue entries and founder-maintained tool mappings."""

import csv
import io
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, urlsplit

from pydantic import BaseModel, HttpUrl

ROOT = Path(__file__).resolve().parents[3]


class Tool(BaseModel):
    id: str
    name: str
    job: str
    url: HttpUrl
    aliases: list[str] = []


class Fact(BaseModel):
    tool: str
    field: str
    value: str
    quote: str
    url: HttpUrl
    retrieved: date
    refresh_days: int
    method: Literal["manual", "model + review"] = "manual"

    def stale(self, today: date) -> bool:
        return today < self.retrieved or today >= self.retrieved + timedelta(days=self.refresh_days)


def clean_link(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
    except ValueError:
        return False
    bad_keys = {"ref", "referrer", "refer", "referral", "via", "aff", "affid", "affiliate", "tag", "irclickid"}
    bad_hosts = {"partnerstack.com", "impact.com", "cj.com", "linksynergy.com", "awin1.com", "shareasale.com"}
    return (
        parsed.scheme == "https" and bool(host) and not parsed.username and not parsed.password
        and all(host != bad and not host.endswith("." + bad) for bad in bad_hosts)
        and all(k.lower() not in bad_keys and not k.lower().startswith(("utm_", "ref_", "aff_"))
                for k, _ in parse_qsl(parsed.query))
    )


TOOLS = {
    item.id: item
    for item in map(Tool.model_validate, json.loads((ROOT / "data/catalogue/tools.json").read_text()))
}
FACTS = [
    item for item in map(Fact.model_validate, json.loads((ROOT / "data/catalogue/facts.json").read_text()))
    if item.tool in TOOLS and item.quote.strip() and clean_link(str(item.url))
]


def export_csv() -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "name", "job", "pricing_page", "field", "value", "quote", "source", "retrieved", "method"])
    for tool in TOOLS.values():
        head = [tool.id, tool.name, tool.job, str(tool.url)]
        facts = [f for f in FACTS if f.tool == tool.id]
        if not facts:
            writer.writerow(head + [""] * 6)
        for fact in facts:
            writer.writerow([*head, fact.field, fact.value, fact.quote, str(fact.url), fact.retrieved, fact.method])
    return buffer.getvalue()
