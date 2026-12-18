"""Statement parsing and evidence-linked spend analysis. Never retains file bodies."""

import csv
import io
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from itertools import pairwise
from statistics import median
from typing import Literal

from pydantic import BaseModel

from .catalogue import TOOLS


class ParseError(ValueError):
    pass


class Mapping(BaseModel):
    date: str
    merchant: str
    amount: str
    currency: str | None = None
    date_order: Literal["MDY", "DMY"] | None = None
    charge_sign: Literal["positive", "negative"] | None = None


class Line(BaseModel):
    row: int
    date: date
    descriptor: str
    amount: Decimal
    currency: str = "USD"


class Charge(BaseModel):
    key: str
    name: str
    tool: str | None
    match: Literal["alias", "suggested", "unmatched", "confirmed"]
    currency: str
    monthly: Decimal
    cadence: Literal["monthly", "annual", "variable", "single"]
    renewal: date | None
    lines: list[Line]


class Activity(BaseModel):
    tool: str
    at: date
    quantity: int
    limit: int | None = None
    source: str


class Finding(BaseModel):
    kind: Literal["Overlap", "Renewal", "Idle", "Plan limit"]
    title: str
    detail: str
    keys: list[str]


class Audit(BaseModel):
    as_of: date
    line_count: int
    totals: dict[str, Decimal]
    charges: list[Charge]
    findings: list[Finding]


def match_key(value: str) -> str:
    return " ".join(re.findall(r"[a-z]+", value.casefold()))


ALIASES = {
    match_key(label): tool.id
    for tool in TOOLS.values() for label in [tool.name, *tool.aliases] if match_key(label)
}

HEADERS = {
    "date": ("date", "transactiondate", "posteddate", "bookingdate", "valuedate"),
    "merchant": ("merchant", "description", "descriptor", "payee", "narration", "details"),
    "amount": ("amount", "transactionamount", "debit", "charge", "amountusd"),
    "currency": ("currency", "currencycode", "ccy"),
}


def find_column(headers: list[str], field: str) -> str | None:
    matches = [header for header in headers if re.sub(r"[^a-z]", "", header.lower()) in HEADERS[field]]
    return matches[0] if len(matches) == 1 else None


def read_date(value: str, order: str | None) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        pass
    if "/" in value and order is None:
        first, second, *_ = value.split("/")
        if first.isdigit() and second.isdigit() and int(first) != int(second):
            if max(int(first), int(second)) <= 12:
                raise ParseError("Choose a date order for ambiguous slash dates.")
            order = "DMY" if int(first) > 12 else "MDY"
    for pattern in (("%d/%m/%Y",) if order == "DMY" else ("%m/%d/%Y",)) + ("%d-%b-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            pass
    raise ParseError("A statement date could not be read. Use ISO dates or select the date order.")


def read_statement(raw: bytes, mapping: Mapping | None = None) -> list[Line]:
    try:
        content = raw.decode("utf-8-sig")
        dialect = csv.Sniffer().sniff(content[:4096], delimiters=",;\t")
        reader = csv.DictReader(io.StringIO(content), dialect=dialect)
    except (UnicodeError, csv.Error) as exc:
        raise ParseError("Upload a UTF-8 CSV with a header and at least one transaction.") from exc
    fields = list(reader.fieldnames or [])
    if len(fields) != len(set(fields)):
        raise ParseError("Use unique column names in the statement header.")
    if mapping is None:
        posted = find_column(fields, "date")
        merchant = find_column(fields, "merchant")
        amount = find_column(fields, "amount")
        if not (posted and merchant and amount):
            raise ParseError("Map the date, merchant and amount columns.")
        mapping = Mapping(date=posted, merchant=merchant, amount=amount, currency=find_column(fields, "currency"))
    required = {mapping.date, mapping.merchant, mapping.amount}
    if len(required) != 3 or not required.issubset(fields) or (mapping.currency and mapping.currency not in fields):
        raise ParseError("Select distinct columns from the statement header.")
    rows: list[Line] = []
    for entry in reader:
        row = reader.line_num
        if row > 10_001:
            raise ParseError("Use a statement with up to 10,000 data lines.")
        if None in entry or any(entry[key] is None for key in required):
            raise ParseError(f"CSV row {row} does not match the header.")
        value = entry[mapping.amount].strip()
        if not value:
            continue
        value = value.removeprefix("(").removesuffix(")") if not value.startswith("(") else "-" + value[1:-1]
        value = value.replace("$", "").replace(",", "").strip()
        try:
            charge = Decimal(value)
            if not charge.is_finite() or abs(charge) > 10**10 or charge.as_tuple().exponent < -4:  # type: ignore[operator]
                raise InvalidOperation
        except InvalidOperation as exc:
            raise ParseError(f"Invalid amount on CSV row {row}.") from exc
        currency = (entry.get(mapping.currency or "") or "USD").strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", currency):
            raise ParseError(f"Use an ISO currency code on CSV row {row}.")
        descriptor = entry[mapping.merchant].strip()
        if not descriptor or len(descriptor) > 256:
            raise ParseError(f"Missing or invalid merchant on CSV row {row}.")
        rows.append(Line(row=row, date=read_date(entry[mapping.date].strip(), mapping.date_order),
                         descriptor=descriptor, amount=charge, currency=currency))
    if not rows:
        raise ParseError("The statement has no transactions.")
    if mapping.charge_sign is None and any(row.amount < 0 for row in rows) and any(row.amount > 0 for row in rows):
        raise ParseError("Select whether charges are positive or negative. The statement contains both signs.")
    sign = -1 if mapping.charge_sign == "negative" or (
        mapping.charge_sign is None and all(row.amount <= 0 for row in rows)
    ) else 1
    result = [line.model_copy(update={"amount": line.amount * sign}) for line in rows if line.amount * sign > 0]
    if not result:
        raise ParseError("The selected charge sign leaves no positive expenses.")
    return result


def merchant_match(descriptor: str) -> tuple[str | None, Literal["alias", "suggested", "unmatched"]]:
    key = match_key(descriptor)
    padded = f" {key} "
    spans = [(padded.index(f" {alias} "), len(alias), alias) for alias in ALIASES if f" {alias} " in padded]
    # Drop aliases nested inside a longer matched alias ("openai" inside "openai chatgpt").
    spans = [span for span in spans if not any(
        other[0] <= span[0] and span[0] + span[1] <= other[0] + other[1] and other[1] > span[1] for other in spans)]
    tools = {ALIASES[alias] for _, _, alias in spans}
    if len(tools) == 1:
        return tools.pop(), "alias"
    if tools:
        # Several tools named in one descriptor: take the earliest name and ask the founder to confirm.
        return ALIASES[min(spans)[2]], "suggested"
    if key:
        score, nearest = max((SequenceMatcher(None, key, alias).ratio(), tool) for alias, tool in ALIASES.items())
        if score >= 0.82:
            return nearest, "suggested"
    return None, "unmatched"


def audit(
    lines: list[Line], as_of: date, usage: list[Activity] | None = None,
    confirmed: dict[str, str | None] | None = None, annual: set[str] | None = None,
) -> Audit:
    groups: dict[tuple[str, str], list[Line]] = defaultdict(list)
    active = [line for line in lines if line.date <= as_of]
    for line in active:
        key = match_key(line.descriptor) or line.descriptor.casefold()
        groups[(key, line.currency)].append(line)

    charges: list[Charge] = []
    findings: list[Finding] = []
    totals: dict[str, Decimal] = defaultdict(Decimal)
    jobs: dict[str, list[Charge]] = defaultdict(list)
    for (key, currency), group in groups.items():
        charge_key = f"{currency}:{key}"
        ordered = sorted(group, key=lambda item: (item.date, item.row))
        tool, guessed = merchant_match(ordered[-1].descriptor)
        match: Literal["alias", "suggested", "unmatched", "confirmed"] = guessed
        if confirmed is not None and charge_key in confirmed:
            tool, match = confirmed[charge_key], "confirmed"
        dates = sorted({entry.date for entry in ordered})
        gaps = [(b - a).days for a, b in pairwise(dates)]
        cadence: Literal["monthly", "annual", "variable", "single"] = "single"
        renewal = None
        latest = dates[-1]
        monthly = sum((entry.amount for entry in ordered if 0 <= (as_of - entry.date).days < 30), Decimal())
        if (annual is not None and key in annual) or (gaps and all(350 <= gap <= 380 for gap in gaps)):
            cadence = "annual"
            renewal = latest + timedelta(days=365)
            monthly = ordered[-1].amount / 12 if renewal >= as_of else monthly
        elif len(gaps) >= 1 and all(24 <= gap <= 37 for gap in gaps):
            recent = [entry.amount for entry in ordered if (latest - entry.date).days <= 95]
            recurring = all(abs(amount - recent[-1]) <= recent[-1] * Decimal("0.10") for amount in recent)
            cadence = "monthly" if recurring else "variable"
            if cadence == "monthly":
                renewal = latest + timedelta(days=int(median(gaps)))
                if as_of <= renewal and monthly == 0:
                    monthly = median(recent)
        elif gaps:
            cadence = "variable"
        name = TOOLS[tool].name if tool is not None else ordered[-1].descriptor
        monthly = monthly.quantize(Decimal("0.01"))
        charge = Charge(key=charge_key, name=name, tool=tool, match=match, currency=currency,
                        monthly=monthly, cadence=cadence, renewal=renewal, lines=ordered)
        charges.append(charge)
        totals[currency] += monthly
        if tool and monthly > 0 and match != "suggested":
            jobs[TOOLS[tool].job].append(charge)
        if renewal and cadence == "annual" and 0 <= (renewal - as_of).days <= 30:
            findings.append(Finding(kind="Renewal", title=name,
                                    detail=f"Estimated annual renewal on {renewal.isoformat()}.", keys=[charge_key]))
        evidence = [entry for entry in usage or [] if entry.tool == tool
                    and 0 <= (as_of - entry.at).days < 30]
        if evidence and monthly > 0 and all(entry.quantity == 0 for entry in evidence):
            findings.append(Finding(kind="Idle", title=name, detail=f"Zero recorded activity in {evidence[-1].source}.",
                                    keys=[charge_key]))
        for entry in sorted(evidence, key=lambda item: item.at, reverse=True)[:1]:
            if entry.limit and entry.quantity * 100 >= entry.limit * 80:
                findings.append(Finding(kind="Plan limit", title=name,
                                        detail=f"{entry.quantity:,} of {entry.limit:,} in {entry.source}.",
                                        keys=[charge_key]))
    for job, same_job in sorted(jobs.items()):
        if len({item.tool for item in same_job}) > 1:
            findings.append(Finding(kind="Overlap", title=job,
                                    detail=" and ".join(sorted({item.name for item in same_job})) + " cover this job.",
                                    keys=[item.key for item in same_job]))
    return Audit(as_of=as_of, line_count=len(active), totals=dict(totals),
                 charges=sorted(charges, key=lambda item: (-item.monthly, item.name)), findings=findings)
