"""Second seeded fictional business: a family clothing shop taking its stock online.

Plans, prices, timings and events here are scenario inputs for the demo, not claims about the vendors.
Hourly value is the owner's own estimate in USD for a small shop, so it is deliberately low.
"""

from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from .decide import Candidate, Kind, Step
from .ingest import Activity, Line, audit
from .sample import START
from .triggers import CatalogueEvent

NAME = "Mira's Cloth House"
PROFILE = {"stage": "Taking the shop online", "team": 2, "revenue": "Small retail shop", "budget": 80,
           "goal": "List all stock online and answer customers within the hour."}
LAUNCH = START + timedelta(days=5)
ANNUAL: set[str] = set()

# Contract amounts in the fictional shop's ledger, not vendor prices.
PLANS = (("SHOPIFY", 39, 3), ("CANVA PRO", 15, 6), ("PHOTOROOM", 13, 9), ("CHATGPT SUBSCRIPTION", 20, 12),
         ("GOOGLE WORKSPACE", 7, 15))

EVENTS = [
    CatalogueEvent(kind="Launch", at=LAUNCH, title="Store builder adds a free description writer", fictional=True,
                   workflow="descriptions",
                   detail="Fictional launch. The online store could now draft product descriptions at no extra cost."),
]


def statement(as_of: date) -> list[Line]:
    result: list[Line] = []
    for index in range(13):
        month = 1 + index % 12
        year = 2026 + index // 12
        for descriptor, cost, day in PLANS:
            when = date(year, month, min(day, monthrange(year, month)[1]))
            if when <= as_of:
                result.append(Line(row=len(result) + 2, descriptor=descriptor, amount=Decimal(cost), date=when))
    return result


def activities(as_of: date) -> list[Activity]:
    at = date(as_of.year, as_of.month, min(as_of.day, 14))
    return [Activity(tool="photoroom", at=at, quantity=230, limit=250, source="fictional usage export (exports)")]


def option(kind: Kind, label: str, mins: str, cost: str, switch: str, quality: int) -> Candidate:
    return Candidate(kind=kind, label=label, minutes=Decimal(mins), cost=Decimal(cost),
                     switching=Decimal(switch), quality=quality)


def workflow(as_of: date) -> list[Step]:
    paid = {item.tool: item.monthly for item in audit(statement(as_of), as_of).charges}
    steps = [
        Step(id="photos", title="Photograph new stock for the store", job="Images and design", owner="Owner",
             audience="Customer", volume=60, hourly=Decimal(6), quality=2, measured=False,
             note="About sixty new pieces a month. Canva is already paid for and also removes backgrounds.",
             current=option("Keep", "Phone photos + Photoroom", "6", str(paid["photoroom"]), "0", 2),
             hand=option("By hand", "Phone photos, no editing", "4", "0", "0", 1),
             alternatives=[option("Consolidate", "Canva background remover (already paid)", "7", "0", "10", 2),
                           option("Better", "Photo studio service (scenario quote)", "1", "90", "20", 3)]),
        Step(id="descriptions", title="Write product descriptions", job="Writing and copy", owner="Owner",
             audience="Customer", volume=60, hourly=Decimal(6), quality=2, measured=False,
             note="One short description per piece. The paid chatbot plan is used for little else.",
             current=option("Keep", "ChatGPT Plus", "3", str(paid["chatgpt"]), "0", 2),
             hand=option("By hand", "Write each description", "8", "0", "0", 2),
             alternatives=[option("Cheaper", "ChatGPT free plan", "4", "0", "0", 2)]),
        Step(id="messages", title="Reply to customer messages", job="Support and email", owner="Owner",
             audience="Customer", volume=300, hourly=Decimal(6), quality=3, measured=False,
             note="Regular customers expect the owner's own replies about fit, fabric and stock.",
             current=option("Keep", "Owner replies on WhatsApp Business", "2", "0", "0", 3),
             hand=option("By hand", "Owner replies on WhatsApp Business", "2", "0", "0", 3),
             alternatives=[option("Cheaper", "AI reply assistant (scenario quote)", "1", "25", "40", 2),
                           option("Better", "Hire part-time help (scenario quote)", "0", "150", "30", 3)]),
    ]
    if as_of >= LAUNCH:
        steps[1] = steps[1].model_copy(update={
            "note": steps[1].note + " A fictional store-builder launch added a free description writer.",
            "alternatives": [*steps[1].alternatives,
                             option("Consolidate", "Store's built-in writer (fictional launch)", "3", "0", "15", 2)],
        })
    return steps
