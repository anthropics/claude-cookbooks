"""Time. Every moment in the shop is timezone-aware and in UTC."""

from datetime import UTC, date, datetime, timedelta


class Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class FixedClock(Clock):
    """A clock for tests: it shows what it was given until it is moved."""

    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment

    def advance(self, **delta: float) -> None:
        self._moment += timedelta(**delta)


def parse_utc(text: str) -> datetime:
    """Read an ISO 8601 time and convert it to UTC. A time without an offset is refused, because
    nobody can say which moment it means."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        raise ValueError(f"{text!r} has no UTC offset")
    return moment.astimezone(UTC)


def day_of(moment: datetime) -> date:
    """The UTC calendar day a moment falls on."""
    return moment.astimezone(UTC).date()
