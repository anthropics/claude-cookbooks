"""Numbers and files for the people who run the shop."""

import csv
import io
from collections import Counter
from collections.abc import Iterable
from dataclasses import astuple

from tinyshop.clock import day_of
from tinyshop.models import Order, Payment, Refund
from tinyshop.pricing import units_in


def _csv(header: list[str], rows: Iterable[list]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def orders_csv(orders: Iterable[Order]) -> str:
    header = ["order_id", "customer_id", "status", "created_at", "units"]
    rows = (
        [order.order_id, order.customer_id, order.status, order.created_at.isoformat(), units_in(order)]
        for order in orders
    )
    return _csv(header, rows)


def refunds_csv(refunds: Iterable[Refund]) -> str:
    rows = []
    for refund in refunds:
        order_id, amount_cents, reason, refunded_at = astuple(refund)
        rows.append([order_id, amount_cents, reason, refunded_at.isoformat()])
    return _csv(["order_id", "amount_cents", "reason", "refunded_at"], rows)


def backlog_summary(orders: Iterable[Order]) -> dict:
    """How much is waiting to be shipped."""
    count = sum(1 for _ in orders)
    units = sum(units_in(order) for order in orders)
    return {"orders": count, "units": units}


def shipped_count(orders: Iterable[Order]) -> int:
    return sum(1 for order in orders if order.status == "shipped")


def revenue_by_day(payments: Iterable[Payment]) -> dict[str, int]:
    """Cents captured per UTC day."""
    days: Counter = Counter()
    for payment in payments:
        days[day_of(payment.captured_at).isoformat()] += payment.amount_cents
    return dict(sorted(days.items()))


def top_skus(orders: Iterable[Order], limit: int = 3) -> list[tuple[str, int]]:
    """The best sellers by units. Equal sellers come in SKU order."""
    units: Counter = Counter()
    for order in orders:
        if order.status == "cancelled":
            continue
        for item in order.items:
            units[item.sku] += item.quantity
    return sorted(units.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
