"""Typed triggers. Each one says why it fired and scores expected monthly value × confidence × urgency.

Only triggers above the interruption threshold reach the founder during the week, capped by their weekly
budget. Everything else waits for the Monday brief.
"""

from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from .decide import Card
from .ingest import Activity, Audit

Kind = Literal["Decision", "Flip reached", "Plan limit", "Renewal", "Price change", "Launch", "Stage change",
               "Waste", "Time creep", "Risk", "Outcome check"]
INTERRUPT_AT = 10.0


class CatalogueEvent(BaseModel):
    """A dated change in the market: a launch, a plan price change or a policy change."""
    kind: Literal["Launch", "Price change", "Risk"]
    at: date
    title: str
    detail: str
    tools: list[str] = []
    workflow: str | None = None
    fictional: bool = False


class StageChange(BaseModel):
    at: date
    before: str
    after: str


class Trigger(BaseModel):
    kind: Kind
    title: str
    detail: str
    workflow: str | None = None
    keys: list[str] = []
    value: Decimal | None
    confidence: float
    urgency: float
    score: float | None
    why: str


def make(kind: Kind, title: str, detail: str, value: Decimal | None, confidence: float, urgency: float,
         workflow: str | None = None, keys: list[str] | None = None) -> Trigger:
    urgency = max(0.0, min(1.0, urgency))
    score = None if value is None else round(float(value) * confidence * urgency, 2)
    why = ("No monthly value to score; shown in the brief." if value is None else
           f"${value:,.2f} a month × {confidence:.0%} confidence × {urgency:.0%} urgency = {score:,.2f}")
    return Trigger(kind=kind, title=title, detail=detail, workflow=workflow, keys=keys or [], value=value,
                   confidence=confidence, urgency=urgency, score=score, why=why)


def card_confidence(card: Card) -> float:
    return 0.7 if card.step.measured else 0.5


def calendar_creep(calendar: dict[str, int], as_of: date) -> list[tuple[str, int, int]]:
    """Categories whose last four weeks are at least 25% (and an hour) above the four weeks before."""
    def week_start(label: str) -> date | None:
        try:
            return date.fromisocalendar(int(label[:4]), int(label[6:8]), 1)
        except ValueError:
            return None
    this_week = as_of - timedelta(days=as_of.weekday())
    recent: dict[str, int] = {}
    earlier: dict[str, int] = {}
    for key, minutes in calendar.items():
        start = week_start(key)
        if start is None or " " not in key:
            continue
        category = key.split(" ", 1)[1]
        weeks_back = (this_week - start).days // 7
        if 0 <= weeks_back < 4:
            recent[category] = recent.get(category, 0) + minutes
        elif 4 <= weeks_back < 8:
            earlier[category] = earlier.get(category, 0) + minutes
    return [(category, minutes, earlier.get(category, 0)) for category, minutes in sorted(recent.items())
            if minutes - earlier.get(category, 0) >= 60 and minutes >= 1.25 * earlier.get(category, 0)]


CATEGORY_JOBS = {"customer": "Meeting notes", "investor": "Decks and presentations", "internal": "Meeting notes"}


def evaluate(*, as_of: date, cards: list[Card], audit: Audit, usage: list[Activity], calendar: dict[str, int],
             decisions: list[tuple[str, str, str, date, int | None]], events: list[CatalogueEvent],
             stage_changes: list[StageChange], outcomes_due: list[tuple[str, int]], suppressed: set[str]) -> list[Trigger]:
    """decisions: (workflow, action, option, at, next_volume) for the latest decision per workflow."""
    found: list[Trigger] = []
    by_id = {card.step.id: card for card in cards}
    charges = {charge.key: charge for charge in audit.charges}
    paid_tools = {charge.tool: charge for charge in audit.charges if charge.tool}

    for card in cards:
        if card.step.id in suppressed or card.winner.blocked or not card.winner.value or card.winner.value <= 0:
            continue
        found.append(make("Decision", card.step.title, f"{card.winner.kind} ranks first under your current numbers.",
                          card.winner.value, card_confidence(card), 0.5, workflow=card.step.id))

    for workflow, action, option, at, next_volume in decisions:
        decided = by_id.get(workflow)
        if decided and next_volume is not None and decided.step.volume >= next_volume:
            found.append(make("Flip reached", decided.step.title,
                              f"Volume reached {decided.step.volume} a month, past the {next_volume} where your "
                              f"{action.lower()} of {option} stops holding. Worth a second look.",
                              decided.winner.value if decided.winner.value and decided.winner.value > 0 else Decimal(0),
                              card_confidence(decided), 0.9, workflow=workflow))

    for finding in audit.findings:
        rows = [charges[key] for key in finding.keys if key in charges]
        monthly = sum((row.monthly for row in rows), Decimal(0))
        if finding.kind == "Plan limit":
            ratios = [a.quantity / a.limit for a in usage if a.limit and any(r.tool == a.tool for r in rows)]
            found.append(make("Plan limit", finding.title, finding.detail, monthly, 0.8, max(ratios, default=0.8),
                              keys=finding.keys))
        elif finding.kind == "Renewal":
            days = min(((row.renewal - as_of).days for row in rows if row.renewal), default=99)
            if 0 <= days <= 14:
                found.append(make("Renewal", finding.title, f"{finding.detail} Review it before it renews.",
                                  monthly, 0.7, 1 - days / 21, keys=finding.keys))
        elif finding.kind == "Idle":
            found.append(make("Waste", finding.title, finding.detail, monthly, 0.8, 0.5, keys=finding.keys))
        elif finding.kind == "Overlap":
            cheapest = min((row.monthly for row in rows), default=Decimal(0))
            found.append(make("Waste", f"Overlap in {finding.title.lower()}", finding.detail, cheapest, 0.4, 0.4,
                              keys=finding.keys))

    for category, recent, earlier in calendar_creep(calendar, as_of):
        job = CATEGORY_JOBS.get(category)
        related = next((c for c in cards if c.step.job == job), None)
        extra = Decimal(recent - earlier) / 60
        value = None
        if related and related.winner.minutes is not None and related.step.current.minutes > 0:
            # Only the share of the extra time the recommended option would save is worth acting on.
            saved = related.step.current.minutes - related.winner.minutes
            share = max(Decimal(0), saved / related.step.current.minutes)
            value = (extra * related.step.hourly * share).quantize(Decimal(".01"))
        found.append(make("Time creep", f"More time in {category} meetings",
                          f"{recent / 60:.1f} hours in the last four weeks, up from {earlier / 60:.1f}."
                          + (f" A better way to “{related.step.title.lower()}” would save part of it."
                             if related and value else ""),
                          value, 0.6, 0.6, workflow=related.step.id if related else None))

    for event in events:
        if not (event.at <= as_of < event.at + timedelta(days=30)):
            continue
        affected = [paid_tools[tool] for tool in event.tools if tool in paid_tools]
        if event.kind == "Launch" and event.workflow in by_id and event.workflow not in suppressed:
            launched = by_id[event.workflow]
            found.append(make("Launch", event.title, event.detail, launched.winner.value, 0.4, 0.6, workflow=event.workflow))
        elif event.kind in ("Price change", "Risk") and affected:
            monthly = sum((row.monthly for row in affected), Decimal(0))
            found.append(make(event.kind, event.title, event.detail, monthly, 0.9, 0.9 if event.kind == "Risk" else 0.6,
                              keys=[row.key for row in affected]))

    for change in stage_changes:
        if change.at <= as_of < change.at + timedelta(days=30):
            found.append(make("Stage change", f"Stage changed to {change.after}",
                              f"From {change.before}. Check quality bars, hourly values and budgets still fit.",
                              None, 0.6, 0.5))

    for workflow, checkpoint in outcomes_due:
        target = by_id.get(workflow)
        found.append(make("Outcome check", f"{checkpoint}-day outcome check",
                          f"Record actual time and spend for {target.step.title.lower() if target else workflow}.",
                          None, 1.0, 0.7, workflow=workflow))

    return sorted(found, key=lambda item: (-(item.score or 0), item.kind, item.title))


def threshold(monthly_budget: int | None) -> float:
    """What is worth an interruption scales with the business: 2% of its monthly tool budget, at least 2."""
    return INTERRUPT_AT if monthly_budget is None else max(2.0, 0.02 * monthly_budget)


def split(triggers: list[Trigger], budget: int, at: float = INTERRUPT_AT) -> tuple[list[Trigger], list[Trigger]]:
    interrupts = [item for item in triggers if item.score is not None and item.score >= at][:budget]
    return interrupts, [item for item in triggers if item not in interrupts]
