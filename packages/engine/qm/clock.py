from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Protocol


class Clock(Protocol):
    def today(self) -> date: ...


class SystemClock:
    def today(self) -> date:
        return datetime.now(UTC).date()


@dataclass(frozen=True)
class SimulatedClock:
    value: date

    def today(self) -> date:
        return self.value
