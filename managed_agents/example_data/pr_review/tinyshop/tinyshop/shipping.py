"""Parcels: what they weigh, what they cost to send, and sending them."""

from collections.abc import Iterable

from tinyshop.catalog import Catalog
from tinyshop.models import Order
from tinyshop.money import rate_of
from tinyshop.orders import OrderBook

BAND_CENTS = {"small": 400, "medium": 900, "large": 1500}
ZONES = {"NL": "home", "BE": "near", "DE": "near", "FR": "near"}
ZONE_FACTOR = {"home": 1, "near": 2, "far": 4}
FLAG_CENTS = {"fragile": 250, "cold": 600}
INSURANCE_RATE = 2


def weight_grams(order: Order, catalog: Catalog) -> int:
    return sum(item.quantity * catalog.weight_of(item.sku) for item in order.items)


def parcel_band(grams: int) -> str:
    if grams <= 500:
        return "small"
    if grams <= 2000:
        return "medium"
    return "large"


def zone_for(country: str) -> str:
    return ZONES.get(country.upper(), "far")


def surcharge_cents(zone: str, flags: Iterable[str]) -> int:
    """What special handling adds. An unknown flag is bad input."""
    total = 0
    for flag in flags:
        if flag not in FLAG_CENTS:
            raise ValueError(f"unknown handling flag {flag!r}")
        total += FLAG_CENTS[flag] * ZONE_FACTOR[zone]
    return total


def goods_discount_rate(goods_cents: int) -> int:
    """How much of the postage the shop pays, as a percentage, given the value of the goods."""
    if goods_cents >= 5000:
        return 100
    if goods_cents >= 2500:
        return 50
    return 0


def postage_cents(grams: int, country: str, goods_cents: int, flags: Iterable[str] = ()) -> int:
    zone = zone_for(country)
    full = BAND_CENTS[parcel_band(grams)] * ZONE_FACTOR[zone]
    return full - rate_of(full, goods_discount_rate(goods_cents)) + surcharge_cents(zone, flags)


def insurance_cents(goods_cents: int) -> int:
    return rate_of(goods_cents, INSURANCE_RATE)


def mark_shipped(book: OrderBook, actor_id: str, order_ids: list[str]) -> list[str]:
    """Ship each order. Returns the ids that do not exist, for the warehouse to look into."""
    unknown = []
    for order_id in order_ids:
        try:
            book.find(order_id)
        except KeyError:
            unknown.append(order_id)
            continue
        book.mark_shipped(actor_id, order_id)
    return unknown
