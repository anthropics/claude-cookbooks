"""What an order costs."""

from dataclasses import dataclass

from tinyshop.config import Settings
from tinyshop.coupons import Coupons
from tinyshop.models import Order
from tinyshop.money import rate_of


@dataclass(frozen=True)
class Quote:
    goods_cents: int  # before discounts
    discount_cents: int
    tax_cents: int
    total_cents: int


def units_in(order: Order) -> int:
    return sum(item.quantity for item in order.items)


def goods_cents(order: Order) -> int:
    """The value of the goods before any discount."""
    return sum(item.quantity * item.unit_cents for item in order.items)


def bulk_rate(units: int, settings: Settings) -> int:
    steps = units // settings.bulk_step_units
    return min(steps * settings.bulk_step_rate, settings.bulk_cap_rate)


def quote(order: Order, coupons: Coupons, settings: Settings) -> Quote:
    """Price an order. Its coupon was checked and redeemed when it was applied, so here it only
    counts."""
    goods = goods_cents(order)
    rate = bulk_rate(units_in(order), settings)
    if order.coupon_code is not None:
        rate = min(rate + coupons.get(order.coupon_code).percent, 100)
    discount = rate_of(goods, rate)
    tax = rate_of(goods - discount, settings.tax_rate)
    return Quote(goods, discount, tax, goods - discount + tax)
