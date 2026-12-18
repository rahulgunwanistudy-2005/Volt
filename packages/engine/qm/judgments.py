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


async def judge(gateway: Gateway, question: Question, evidence: str) -> Judgment:
    labels = ["yes", "no"] if question.kind == "boolean" else question.labels
    task = f"Choose an exact label from {labels!r}. Answer only this question: {question.prompt}"
    votes: Counter[str] = Counter()
    for index in range(5):
        answer = await gateway.ask(task, evidence, Answer, temperature=0.5, sample=index)
        if answer.label not in labels:
            raise NeedsReview("The answer did not match the predefined labels.")
        votes[answer.label] += 1
    winner, count = votes.most_common(1)[0]
    if count < 3:
        raise NeedsReview("No option received a majority of samples.")
    return Judgment(question=question, answer=winner, raw_probability=count / 5)
