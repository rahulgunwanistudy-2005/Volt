"""Seeded fictional business. Plans, quotes, timings and launch events here are scenario inputs."""

from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from random import Random

from .decide import Candidate, Kind, Step
from .ingest import Activity, Line, audit
from .triggers import CatalogueEvent

START = date(2026, 12, 18)
LAUNCH = START + timedelta(days=5)
PROFILE = {"stage": "Pre-seed", "team": 4, "revenue": "Early recurring revenue", "budget": 650,
           "goal": "Raise a seed round and preserve time for customer calls."}
ANNUAL = {"loom atlassian"}
RISK = START + timedelta(days=10)

# Fictional market events for the time-travel demo. They are not claims about the real vendors.
EVENTS = [
    CatalogueEvent(kind="Launch", at=LAUNCH, title="New Canva pitch workflow", fictional=True, workflow="decks",
                   detail="Fictional launch. It could change the investor deck comparison."),
    CatalogueEvent(kind="Risk", at=RISK, title="Otter policy change", fictional=True, tools=["otter"],
                   detail="Fictional policy change: recordings may be used to train models unless you opt out."),
]

# Contract amounts in the fictional company's ledger, not vendor prices.
PLANS = (
    ("FATHOM VIDEO", 29, 5), ("OTTER AI", 24, 7), ("GRAMMARLY INC", 30, 5),
    ("NOTION LABS", 48, 5), ("GITHUB COPILOT", 19, 8), ("CANVA PRO", 15, 8),
    ("FIGMA", 32, 9), ("PERPLEXITY AI", 20, 10), ("CALENDLY", 12, 12),
    ("GOOGLE WORKSPACE", 28, 5), ("CURSOR AI", 20, 14), ("DESCRIPT", 16, 14),
    ("FRONT APP", 19, 5), ("OPENAI API", 20, 9),
)


def statement(as_of: date, seed: int = 20261218) -> list[Line]:
    rng = Random(seed)
    result: list[Line] = []
    for index in range(13):
        month = 1 + index % 12
        year = 2026 + index // 12
        for descriptor, cost, day in PLANS:
            when = date(year, month, min(day, monthrange(year, month)[1]))
            amount = Decimal(cost + 5 * index + rng.randrange(0, 4) if descriptor == "OPENAI API" else cost)
            if when <= as_of:
                result.append(Line(row=len(result) + 2, descriptor=descriptor, amount=amount, date=when))
    for when in (date(2026, 1, 4), date(2027, 1, 4)):
        if when <= as_of:
            result.append(Line(row=len(result) + 2, descriptor="LOOM ATLASSIAN", amount=Decimal(144), date=when))
    return result


def activities(as_of: date) -> list[Activity]:
    at = date(as_of.year, as_of.month, min(as_of.day, 14))
    return [Activity(tool="otter", at=at, quantity=275, limit=300, source="fictional usage export (minutes)"),
            Activity(tool="grammarly", at=at, quantity=0, source="fictional monthly activity export")]


def option(kind: Kind, label: str, mins: str, cost: str, switch: str, quality: int) -> Candidate:
    return Candidate(kind=kind, label=label, minutes=Decimal(mins), cost=Decimal(cost),
                     switching=Decimal(switch), quality=quality)


def workflow(as_of: date) -> list[Step]:
    stacks = audit(statement(as_of), as_of, activities(as_of), annual=ANNUAL)
    paid = {item.tool: item.monthly for item in stacks.charges}
    workflow = [
        Step(id="meetings", title="Consolidate customer call notes", job="Meeting notes", owner="Customer success",
             audience="Internal", volume=24, hourly=Decimal(55), quality=2, measured=False,
             note="Call reviews are estimated from the fictional calendar. Fathom is already paid for.",
             current=option("Keep", "Fathom + Otter", "12", str(paid["otter"]), "0", 3),
             hand=option("By hand", "Take notes during the call", "18", "0", "0", 2),
             alternatives=[option("Consolidate", "Use Fathom alone", "8", "0", "54", 3),
                           option("Cheaper", "Fathom Free for this step", "13", "0", "72", 2),
                           option("Better", "Fathom Team (scenario quote)", "7", "47", "120", 3)]),
        Step(id="decks", title="Prepare the investor deck", job="Decks and presentations", owner="Founder",
             audience="Investor", volume=1, hourly=Decimal(60), quality=3, measured=True,
             note="The fictional task log records one deck at three hours. Tool time and quality are pilot estimates.",
             current=option("Keep", "By hand in Google Slides", "180", "0", "0", 3),
             hand=option("By hand", "Write and design each deck", "180", "0", "0", 3),
             alternatives=[option("Cheaper", "Gamma Free", "95", "0", "60", 2),
                           option("Better", "Gamma Pro (scenario quote)", "125", "30", "240", 3),
                           option("Consolidate", "Draft in Canva", "155", "0", "70", 2)]),
        Step(id="support", title="Reply to customer support by hand", job="Support and email", owner="Founder",
             audience="Customer", volume=40, hourly=Decimal(60), quality=3, measured=True,
             note="The fictional task log records six hours for forty threads. Review time is estimated.",
             current=option("Keep", "Manual replies on the paid support seat", "9", str(paid["front"]), "0", 3),
             hand=option("By hand", "Reply in the shared inbox", "9", "0", "0", 3),
             alternatives=[option("Cheaper", "AI reply draft (scenario quote)", "6", "10", "120", 2),
                           option("Better", "Dedicated support assistant (scenario quote)", "5", "180", "150", 3),
                           option("Consolidate", "Use workspace drafts", "8", "0", "150", 3)]),
    ]
    if as_of >= LAUNCH:
        deck = workflow[1]
        workflow[1] = deck.model_copy(update={
            "note": deck.note + " The fictional catalogue added a new Canva workflow after the demo launch date.",
            "alternatives": [*deck.alternatives[:2], option("Consolidate", "New Canva pitch workflow", "95", "0", "45", 3)],
        })
    return workflow
