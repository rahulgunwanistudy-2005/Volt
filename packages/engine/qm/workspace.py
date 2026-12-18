"""Founder checkpoints and scheduled briefing state."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from .decide import Card, Kind, Step, score
from .ingest import Activity, Audit, Line, audit
from .sample import ANNUAL, LAUNCH, START, activities, statement, workflow


class Profile(BaseModel):
    name: str = Field(default="My business", min_length=1, max_length=80)
    stage: str = Field(default="Exploring", max_length=80)
    team: int = Field(default=1, ge=1, le=10000)
    revenue: str = Field(default="", max_length=80)
    budget: int | None = Field(default=None, ge=0)
    goal: str = Field(default="", max_length=300)
    interruptions: int = Field(default=3, ge=0, le=20)


Reason = Literal["Quality", "Switching effort", "Data policy", "Cost", "Timing", "Already tried"]


class Action(BaseModel):
    workflow: str
    action: Literal["Adopt", "Pilot", "Defer", "Reject"]
    option: Kind
    reason: Reason | None = None
    until: date | None = None


class Decision(Action):
    id: str = Field(default_factory=lambda: str(uuid4()))
    at: date
    volume: int
    next_volume: int | None = None


class PilotResult(BaseModel):
    decision_id: str
    baseline_minutes: int = Field(ge=0, le=60000)
    trial_minutes: int = Field(ge=0, le=60000)
    baseline_quality: int = Field(ge=1, le=3)
    trial_quality: int = Field(ge=1, le=3)
    note: str = Field(default="", max_length=300)


class Outcome(BaseModel):
    decision_id: str
    checkpoint: Literal[30, 90]
    monthly_minutes: int = Field(ge=0, le=10000000)
    monthly_cost: Decimal = Field(ge=0, le=1000000)
    note: str = Field(default="", max_length=300)


class TaskEntry(BaseModel):
    workflow: str
    minutes: int = Field(gt=0, le=60000)
    at: date


class Workspace(BaseModel):
    sample: bool = False
    clock: date = START
    profile: Profile = Field(default_factory=Profile)
    lines: list[Line] = Field(default_factory=list)
    matches: dict[str, str | None] = Field(default_factory=dict)
    usage: list[Activity] = Field(default_factory=list)
    calendar: dict[str, int] = Field(default_factory=dict)
    tasks: list[TaskEntry] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)
    gut: dict[str, Kind] = Field(default_factory=dict)
    decisions: list[Decision] = Field(default_factory=list)
    pilots: dict[str, PilotResult] = Field(default_factory=dict)
    outcomes: list[Outcome] = Field(default_factory=list)
    dismissed_preferences: set[str] = Field(default_factory=set)


class Signal(BaseModel):
    title: str
    detail: str
    score: float | None
    workflow: str | None = None


class View(BaseModel):
    sample: bool
    profile: Profile
    audit: Audit
    cards: list[Card]
    market: list[Signal]
    brief: list[Signal]
    interrupts: list[Signal]
    gut: dict[str, Kind]
    gut_matches: int
    decisions: list[Decision]
    preferences: list[Decision]
    pilots: dict[str, PilotResult]
    outcomes: list[Outcome]
    suppressed: list[str]
    calendar: dict[str, int]


def current_steps(ws: Workspace) -> list[Step]:
    steps = workflow(ws.clock) if ws.sample else []
    indexed = {step.id: step for step in steps}
    indexed.update({step.id: step for step in ws.steps})
    for key, step in indexed.items():
        window = [t.minutes for t in ws.tasks if t.workflow == key and 0 <= (ws.clock - t.at).days < 30]
        if window:
            current = step.current.model_copy(update={"minutes": sum(window) / len(window)})
            current = type(step.current).model_validate(current.model_dump())
            indexed[key] = step.model_copy(update={"volume": len(window), "measured": True, "current": current,
                                                  "note": "Time and volume from the last 30 days of your task log."})
    return list(indexed.values())


def view(ws: Workspace, today: date) -> View:
    as_of = ws.clock if ws.sample else today
    usage = activities(as_of) if ws.sample else ws.usage
    analysis = audit(statement(as_of) if ws.sample else ws.lines, as_of, usage, ws.matches,
                     ANNUAL if ws.sample else None)
    cards = sorted((score(step) for step in current_steps(ws)), key=lambda card: -(card.winner.value or 0))
    latest = {decision.workflow: decision for decision in ws.decisions}
    preferences = [decision for decision in latest.values()
                   if decision.action == "Reject" and decision.workflow not in ws.dismissed_preferences]
    suppressed: set[str] = set()
    signals: list[Signal] = []
    for card in cards:
        prior = latest.get(card.step.id)
        if prior and prior.action == "Defer" and prior.until and as_of < prior.until:
            suppressed.add(card.step.id)
        if (
            prior in preferences and prior is not None and prior.option == card.winner.kind
            and (prior.next_volume is None or card.step.volume < prior.next_volume)
        ):
            suppressed.add(card.step.id)
        if card.step.id not in suppressed and card.winner.value and card.winner.value > 0 and not card.winner.blocked:
            signals.append(Signal(title=card.step.title, detail=f"{card.winner.kind} ranks first.",
                                  score=float(card.winner.value) * 0.6, workflow=card.step.id))
    for finding in analysis.findings:
        if finding.kind == "Renewal" and not any(
            c.key in finding.keys and c.renewal and (c.renewal - as_of).days <= 14 for c in analysis.charges
        ):
            continue
        signals.append(Signal(title=finding.title, detail=finding.detail, score=None))
    for decision in latest.values():
        if decision.action == "Adopt":
            days = (as_of - decision.at).days
            verified = {(outcome.decision_id, outcome.checkpoint) for outcome in ws.outcomes}
            for checkpoint in (30, 90):
                if days >= checkpoint and (decision.id, checkpoint) not in verified:
                    signals.append(Signal(title=f"{checkpoint}-day outcome check",
                                          detail=f"Record actual time and spend for {decision.workflow}.",
                                          score=None, workflow=decision.workflow))
    market: list[Signal] = []
    if ws.sample and LAUNCH <= as_of < LAUNCH + timedelta(days=30):
        launch = Signal(title="New Canva pitch workflow", detail="Fictional launch. Review the investor deck comparison.",
                        score=None, workflow="decks")
        market.append(launch)
        if "decks" not in suppressed:
            signals.append(launch)
    ranked = sorted(signals, key=lambda item: -(item.score or 0))
    # The current briefing is a view. Delivery uses separately scheduled jobs.
    interruptions = [item for item in ranked if item.score is not None and item.score >= 25][:ws.profile.interruptions]
    return View(sample=ws.sample, profile=ws.profile, audit=analysis, cards=cards, market=market,
                brief=[item for item in ranked if item not in interruptions], interrupts=interruptions,
                gut=ws.gut, gut_matches=sum(ws.gut.get(card.step.id) == card.winner.kind for card in cards),
                decisions=ws.decisions, preferences=preferences, pilots=ws.pilots, outcomes=ws.outcomes,
                suppressed=sorted(suppressed), calendar=ws.calendar)
