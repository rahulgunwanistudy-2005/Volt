"""An explainer that can select only claims already computed by the engine."""

import json
from typing import Literal

from pydantic import BaseModel, Field

from .decide import Card
from .llm import Gateway, NeedsReview

Claim = Literal["recommendation", "time", "value", "flip", "caveat", "next_step"]


class Selection(BaseModel, extra="forbid"):
    claims: list[Claim] = Field(min_length=3, max_length=6)


class Explanation(BaseModel):
    sentences: list[str]
    method: Literal["verified model selection", "deterministic"]
    review_note: str | None = None


def claim_bundle(card: Card) -> dict[Claim, str]:
    bundle: dict[Claim, str] = {
        "recommendation": card.explanation[0], "time": card.explanation[1],
        "next_step": card.explanation[2], "caveat": card.caveat,
    }
    if not card.winner.blocked and card.winner.value is not None:
        bundle["value"] = f"The estimated net monthly value is ${card.winner.value:,.2f}."
    if card.flip:
        bundle["flip"] = f"At {card.flip.volume} tasks a month, {card.flip.option} first beats {card.flip.against}."
    return bundle


def check(selection: Selection, bundle: dict[Claim, str]) -> list[str]:
    order = selection.claims
    if set(order) > set(bundle) or any(claim not in bundle for claim in order) or len(order) != len(set(order)):
        raise NeedsReview("Explanation selected an unsupported or duplicated claim.")
    if order[0] != "recommendation" or not {"caveat", "next_step"} & set(order):
        raise NeedsReview("Explanation omitted the decision or review context.")
    return [bundle[claim] for claim in order]


async def explain(card: Card, gateway: Gateway) -> Explanation:
    bundle = claim_bundle(card)
    try:
        selection = await gateway.ask(
            "Select three to six supplied claim keys for a decision briefing. Start with recommendation. "
            "Use each key at most once, and include caveat or next_step. Do not invent claims.",
            json.dumps(bundle), Selection, private=True,
        )
        return Explanation(sentences=check(selection, bundle), method="verified model selection")
    except NeedsReview as exc:
        return Explanation(sentences=card.explanation, method="deterministic", review_note=str(exc))
