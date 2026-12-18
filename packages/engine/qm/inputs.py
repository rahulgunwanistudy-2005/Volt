"""Bounded imports for calendar aggregates and generic provider usage exports."""

import csv
import io
import json
import re
from collections import defaultdict
from datetime import date, datetime

from pydantic import ValidationError

from .catalogue import TOOLS
from .ingest import Activity, ParseError


def calendar_summary(raw: bytes) -> dict[str, int]:
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeError as exc:
        raise ParseError("Export the calendar as UTF-8 ICS.") from exc
    content = re.sub(r"\r?\n[ \t]", "", content)
    if "BEGIN:VCALENDAR" not in content:
        raise ParseError("Choose an ICS calendar export.")
    results: dict[str, int] = defaultdict(int)
    for block in re.findall(r"BEGIN:VEVENT\s*(.*?)\s*END:VEVENT", content, flags=re.DOTALL):
        entries: dict[str, str] = {}
        for line in block.splitlines():
            field, delimiter, value = line.partition(":")
            prop = field.split(";")[0]
            if delimiter and prop in {"SUMMARY", "DTSTART", "DTEND"}:
                entries[prop] = value
        start_raw, end_raw = entries.get("DTSTART", ""), entries.get("DTEND", "")
        try:
            start = datetime.strptime(start_raw.rstrip("Z"), "%Y%m%dT%H%M%S")
            end = datetime.strptime(end_raw.rstrip("Z"), "%Y%m%dT%H%M%S")
        except ValueError:
            continue
        title = entries.get("SUMMARY", "").lower()
        labels = {"customer": r"customer|client|demo", "investor": r"investor|pitch|fundrais",
                  "recruiting": r"interview|candidate", "focus": r"focus|deep work"}
        label = next((name for name, pattern in labels.items() if re.search(pattern, title)), "internal")
        week = start.date().isocalendar()
        minutes = int((end - start).total_seconds() / 60)
        if minutes > 0:
            results[f"{week.year}-W{week.week:02} {label}"] += minutes
    return dict(sorted(results.items()))


def usage_records(raw: bytes) -> list[Activity]:
    try:
        decoded = raw.decode("utf-8-sig").strip()
        rows = json.loads(decoded) if decoded.startswith(("[", "{")) else csv.DictReader(io.StringIO(decoded))
        if isinstance(rows, dict):
            rows = rows["data"]
        output = [
            Activity(tool=entry["tool"], at=date.fromisoformat(entry["date"]), quantity=int(entry["quantity"]),
                     limit=int(entry["limit"]) if entry.get("limit") else None, source="founder usage export")
            for entry in rows
        ]
    except (KeyError, TypeError, ValueError, UnicodeError, ValidationError) as exc:
        raise ParseError("Use usage CSV or JSON with tool, date, quantity and optional limit fields.") from exc
    if not output or any(row.tool not in TOOLS or row.quantity < 0 or (row.limit is not None and row.limit <= 0)
                         for row in output):
        raise ParseError("Use a catalogue tool ID and non-negative activity in every usage row.")
    return output
