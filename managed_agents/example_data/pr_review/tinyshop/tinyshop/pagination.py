"""Lists of orders, a page at a time."""

from collections.abc import Iterable

from tinyshop.models import Order


def _key(order: Order) -> tuple[str, str]:
    return (order.created_at.isoformat(), order.order_id)


def page(
    orders: Iterable[Order], after: str | None, limit: int
) -> tuple[list[Order], str | None]:
    """One page, oldest first, and the cursor for the next page (None on the last one). Pass that
    cursor back as `after`."""
    if limit < 1:
        raise ValueError("a page holds at least one order")
    ordered = sorted(orders, key=_key)
    if after is not None:
        stamp, _, order_id = after.partition("|")
        ordered = [order for order in ordered if _key(order) > (stamp, order_id)]
    chunk = ordered[:limit]
    cursor = "|".join(_key(chunk[-1])) if len(ordered) > limit else None
    return chunk, cursor
