"""Typed answers to questions about public evidence, with optional calibration."""

from collections import Counter
from typing import Literal

from pydantic import BaseModel, Field

from .llm import Gateway, NeedsReview


class Question(BaseModel):
    prompt: str = Field(min_length=1, max_length=300)
    kind: Literal["boolean", "choice", "ordinal"]
    labels: list[str] = Field(min_length=2, max_length=7)


class Answer(BaseModel, extra="forbid"):
    label: str


class Judgment(BaseModel):
    question: Question
    answer: str
    raw_probability: float
    calibrated_probability: float | None = None
    probability_source: Literal["vote share"] = "vote share"


class Labelled(BaseModel):
    probability: float = Field(ge=0, le=1)
    correct: bool


class CalibrationPoint(BaseModel):
    through: float
    accuracy: float


class Calibration(BaseModel):
    points: list[CalibrationPoint] = Field(min_length=1)

    def calibrated(self, probability: float) -> float:
        return next((point.accuracy for point in self.points if probability <= point.through),
                    self.points[-1].accuracy)


def fit_isotonic(dev: list[Labelled]) -> Calibration:
    if not dev:
        raise ValueError("A labelled development set is required.")
    groups: dict[float, list[bool]] = {}
    for item in dev:
        groups.setdefault(item.probability, []).append(item.correct)
    blocks: list[tuple[float, int, int]] = []
    for upper, labels in sorted(groups.items()):
        blocks.append((upper, sum(labels), len(labels)))
        while len(blocks) > 1:
            _, previous_hits, previous_count = blocks[-2]
            edge, hits, count = blocks[-1]
            if previous_hits * count <= hits * previous_count:
                break
            blocks[-2:] = [(edge, previous_hits + hits, previous_count + count)]
    return Calibration(points=[CalibrationPoint(through=edge, accuracy=hits / count)
                               for edge, hits, count in blocks])


def reliability(rows: list[Labelled], bins: int = 10) -> tuple[list[dict[str, float]], float | None]:
    breakdown: list[dict[str, float]] = []
    if not rows:
        return breakdown, None
    for bucket in range(bins):
        group = [row for row in rows if min(int(row.probability * bins), bins - 1) == bucket]
        if group:
            breakdown.append({"count": len(group), "confidence": sum(row.probability for row in group) / len(group),
                              "accuracy": sum(row.correct for row in group) / len(group)})
    error = sum(abs(row["confidence"] - row["accuracy"]) * row["count"] for row in breakdown) / len(rows)
    return breakdown, error


SAMPLES = 5


def allowed_labels(question: Question) -> list[str]:
    return ["yes", "no"] if question.kind == "boolean" else question.labels


async def votes(gateway: Gateway, question: Question, evidence: str) -> Counter[str]:
    """Self-consistency samples. Off-list answers count as their own label so they lower the vote share."""
    labels = allowed_labels(question)
    task = f"Choose an exact label from {labels!r}. Answer only this question: {question.prompt}"
    tally: Counter[str] = Counter()
    for index in range(SAMPLES):
        answer = await gateway.ask(task, evidence, Answer, temperature=0.5, sample=index)
        tally[answer.label if answer.label in labels else "<off-list>"] += 1
    return tally


def decide_votes(question: Question, tally: Counter[str],
                 calibration: Calibration | None = None) -> Judgment:
    winner, count = tally.most_common(1)[0]
    if winner == "<off-list>":
        raise NeedsReview("The answer did not match the predefined labels.")
    if count <= SAMPLES // 2:
        raise NeedsReview("No option received a majority of samples.")
    probability = count / SAMPLES
    return Judgment(question=question, answer=winner, raw_probability=probability,
                    calibrated_probability=calibration.calibrated(probability) if calibration else None)


async def judge(gateway: Gateway, question: Question, evidence: str,
                calibration: Calibration | None = None) -> Judgment:
    return decide_votes(question, await votes(gateway, question, evidence), calibration)
