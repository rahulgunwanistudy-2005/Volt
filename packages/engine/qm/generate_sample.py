"""Generate the public fictional inputs from the same ledger used by the demo."""

import csv
import json
from datetime import date, timedelta
from pathlib import Path

from .sample import PROFILE, START, statement, workflow

OUT = Path("data/sample")


def generate() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "statement.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Date", "Description", "Amount", "Currency"])
        for row in statement(START):
            writer.writerow([row.date, row.descriptor, row.amount, row.currency])

    records = [
        {"tool": "openai", "date": row.date.isoformat(), "quantity": int(row.amount * 10000),
         "fictional_invoice_usd": str(row.amount)}
        for row in statement(START) if row.descriptor == "OPENAI API"
    ]
    records.extend([
        {"tool": "otter", "date": "2026-12-14", "quantity": 275, "limit": 300},
        {"tool": "grammarly", "date": "2026-12-14", "quantity": 0},
    ])
    (OUT / "usage.json").write_text(json.dumps(records, indent=2) + "\n")
    (OUT / "profile.json").write_text(json.dumps({"fictional": True, "name": "Lumen", **PROFILE}, indent=2) + "\n")
    with (OUT / "tasks.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["workflow", "date", "minutes", "fictional"])
        for month in range(1, 13):
            writer.writerow(["decks", date(2026, month, 10), 180, True])
            for index in range(40):
                writer.writerow(["support", date(2026, month, index % 15 + 1), 9, True])
    cal = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Quartermaster//Fictional Lumen//EN"]
    for month in range(1, 13):
        start = date(2026, month, 1)
        meeting_count = workflow(START)[0].volume if month == 12 else workflow(START)[0].volume // 2
        for index in range(meeting_count):
            stamp = (start + timedelta(days=index % 16)).strftime("%Y%m%d")
            hour = f"{9 + index // 16:02}"
            cal += ["BEGIN:VEVENT", f"UID:sample-{month}-{index}@quartermaster.invalid",
                    f"DTSTAMP:{stamp}T080000Z", f"DTSTART:{stamp}T{hour}0000Z", f"DTEND:{stamp}T{hour}3000Z",
                    "SUMMARY:Fictional customer call", "END:VEVENT"]
    (OUT / "calendar.ics").write_text("\r\n".join([*cal, "END:VCALENDAR"]) + "\r\n", newline="")


if __name__ == "__main__":
    generate()
