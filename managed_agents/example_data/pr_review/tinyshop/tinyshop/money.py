"""Sums in whole cents."""


def rate_of(cents: int, rate: int) -> int:
    """The given rate of an amount, rounded half up. The rate is a whole percent: 8 means 8 percent."""
    return (cents * rate + 50) // 100


def split_evenly(total_cents: int, parts: int) -> list[int]:
    """Split an amount into parts that differ by at most one cent and add up to the amount."""
    if parts < 1:
        raise ValueError("at least one part")
    share, left_over = divmod(total_cents, parts)
    return [share + 1 if index < left_over else share for index in range(parts)]


def format_cents(cents: int) -> str:
    """1234 reads as 12.34."""
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole}.{fraction:02d}"
