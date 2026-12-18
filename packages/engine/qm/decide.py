"""Deterministic ranking with explicit assumptions and an auditable formula."""

from decimal import ROUND_FLOOR, Decimal
from typing import Literal

from pydantic import BaseModel, Field

Kind = Literal["Keep", "By hand", "Cheaper", "Better", "Consolidate"]
KINDS: tuple[Kind, ...] = ("Keep", "By hand", "Cheaper", "Better", "Consolidate")
ZERO = Decimal()


class Candidate(BaseModel):
    kind: Kind
    label: str = Field(min_length=1, max_length=120)
    minutes: Decimal = Field(ge=0, le=60000)
    cost: Decimal = Field(ge=0, le=10**6)
    switching: Decimal = Field(default=Decimal(0), ge=0, le=10**6)
    quality: int | None = Field(default=None, ge=1, le=3)
    blocked: str | None = Field(default=None, max_length=200)


class Step(BaseModel):
    id: str
    title: str = Field(min_length=1, max_length=120)
    job: str
    owner: str
    audience: str
    volume: int = Field(ge=0, le=100000)
    hourly: Decimal = Field(ge=0, le=100000)
    quality: int = Field(ge=1, le=3)
    payback: int = Field(default=3, ge=1, le=36)
    measured: bool
    note: str
    current: Candidate
    hand: Candidate
    alternatives: list[Candidate] = Field(default_factory=list, max_length=3)


class Option(BaseModel):
    kind: Kind
    label: str
    minutes: Decimal | None
    cost: Decimal | None
    quality: int | None
    switching: Decimal | None
    hours_saved: Decimal | None
    value: Decimal | None
    blocked: str | None


class Flip(BaseModel):
    option: Kind
    against: Kind
    volume: int


class Card(BaseModel):
    step: Step
    winner: Option
    options: list[Option]
    alternative: Option | None
    flip: Flip | None
    confidence: Literal["Founder estimate", "Needs your review"]
    caveat: str
    explanation: list[str]


def net_value(hours_saved: Decimal, hourly: Decimal, new_cost: Decimal, current_cost: Decimal,
              switch: Decimal, payback: int) -> Decimal:
    return hours_saved * hourly - (new_cost - current_cost) - switch / payback


def first_better_volume(winner: Candidate, challenger: Candidate, step: Step) -> int | None:
    gain = (winner.minutes - challenger.minutes) * step.hourly / 60
    gap = challenger.cost - winner.cost + (challenger.switching - winner.switching) / step.payback
    if gain <= 0:
        return None
    minimum = max(0, int((gap / gain).to_integral_value(rounding=ROUND_FLOOR)) + 1)
    return minimum if minimum > step.volume else None


def score(step: Step) -> Card:
    candidates: dict[Kind, Candidate] = {item.kind: item for item in step.alternatives if item.kind not in ("Keep", "By hand")}
    candidates["Keep"] = step.current.model_copy(update={"kind": "Keep", "switching": ZERO})
    candidates["By hand"] = step.hand.model_copy(update={"kind": "By hand"})
    options: list[Option] = []
    eligible: list[tuple[Decimal, Option]] = []
    for kind in KINDS:
        candidate = candidates.get(kind)
        if candidate is None:
            options.append(Option(kind=kind, label="No verified option", minutes=None, cost=None, quality=None,
                                  switching=None, hours_saved=None, value=None, blocked="Add an estimate to compare."))
            continue
        hours = (step.current.minutes - candidate.minutes) * step.volume / 60
        value = net_value(hours, step.hourly, candidate.cost, step.current.cost, candidate.switching, step.payback)
        blocked = candidate.blocked
        if not blocked and candidate.quality is None:
            blocked = "Quality needs your review."
        if not blocked and candidate.quality is not None and candidate.quality < step.quality:
            blocked = "Below the selected quality bar."
        option = Option(kind=kind, label=candidate.label, minutes=candidate.minutes, cost=candidate.cost,
                        quality=candidate.quality, switching=candidate.switching,
                        hours_saved=hours.quantize(Decimal(".01")), value=value.quantize(Decimal(".01")),
                        blocked=blocked)
        options.append(option)
        if not blocked:
            eligible.append((value, option))

    eligible.sort(key=lambda pair: pair[0], reverse=True)
    winner = eligible[0][1] if eligible else options[0]
    alternative = eligible[1][1] if len(eligible) > 1 else None
    thresholds = [
        (volume, item.kind) for _, item in eligible[1:]
        if (volume := first_better_volume(candidates[winner.kind], candidates[item.kind], step)) is not None
    ]
    first = min(thresholds) if thresholds else None
    flip = Flip(volume=first[0], option=first[1], against=winner.kind) if first else None
    caveat = "Review the time and quality estimates on a real task. Future invoices and policy changes are unverified."
    if not eligible:
        lead = "All options need review at this quality bar."
    else:
        lead = f"{winner.kind} ranks first under the current assumptions."
    detail = f"At {step.volume:,} tasks a month, this changes time by {winner.hours_saved} hours saved."
    next_step = ("Compare the quality and switching assumptions before committing."
                 if eligible else "Review the constraints and test an option before committing.")
    return Card(step=step, winner=winner, options=options, alternative=alternative, flip=flip,
                confidence="Founder estimate" if eligible else "Needs your review", caveat=caveat,
                explanation=[lead, detail, next_step])
