"""Every table the shop keeps, with all-or-nothing changes and a JSON save file."""

import copy
import json
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import fields, is_dataclass
from datetime import datetime

from tinyshop.models import Coupon, LineItem, Order, Payment, Product, Refund, User

# The tables that a transaction puts back and that a save file holds. Metrics are left out on purpose.
TABLES = (
    "users",
    "products",
    "orders",
    "stock",
    "reserved",
    "coupons",
    "used_coupons",
    "payments",
    "refunds",
    "points",
    "audit",
)


def _plain(value: object) -> object:
    """A record, or a table of records, as something json can write."""
    if is_dataclass(value):
        return {each.name: _plain(getattr(value, each.name)) for each in fields(value)}
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


def _order(raw: dict) -> Order:
    return Order(
        order_id=raw["order_id"],
        customer_id=raw["customer_id"],
        created_at=datetime.fromisoformat(raw["created_at"]),
        items=[LineItem(**item) for item in raw["items"]],
        notes=list(raw["notes"]),
        status=raw["status"],
        coupon_code=raw["coupon_code"],
    )


def _coupon(raw: dict) -> Coupon:
    return Coupon(raw["code"], raw["percent"], datetime.fromisoformat(raw["expires_at"]))


def _payment(raw: dict) -> Payment:
    return Payment(raw["order_id"], raw["amount_cents"], datetime.fromisoformat(raw["captured_at"]))


def _refund(raw: dict) -> Refund:
    return Refund(**{**raw, "refunded_at": datetime.fromisoformat(raw["refunded_at"])})


class Store:
    def __init__(self) -> None:
        self.users: dict[str, User] = {}
        self.products: dict[str, Product] = {}
        self.orders: dict[str, Order] = {}
        self.stock: dict[str, int] = {}  # sku -> units free to sell
        self.reserved: dict[str, dict[str, int]] = {}  # order id -> sku -> units held for it
        self.coupons: dict[str, Coupon] = {}
        self.used_coupons: dict[str, list[str]] = {}  # customer id -> codes
        self.payments: dict[str, Payment] = {}  # order id -> the one capture
        self.refunds: dict[str, list[Refund]] = {}  # order id -> refunds
        self.points: dict[str, int] = {}  # customer id -> loyalty points
        self.audit: list[dict] = []
        self.metrics: Counter = Counter()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """All or nothing. If the block raises, every table goes back to what it was and the
        exception carries on. Fetch records again afterwards: the old objects are stale."""
        before = {name: copy.deepcopy(getattr(self, name)) for name in TABLES}
        try:
            yield
        except Exception:
            for name, table in before.items():
                setattr(self, name, table)
            raise

    def save(self) -> str:
        return json.dumps({name: _plain(getattr(self, name)) for name in TABLES}, sort_keys=True)

    @classmethod
    def load(cls, text: str) -> "Store":
        raw = json.loads(text)
        store = cls()
        store.users = {key: User(**item) for key, item in raw["users"].items()}
        store.products = {key: Product(**item) for key, item in raw["products"].items()}
        store.orders = {key: _order(item) for key, item in raw["orders"].items()}
        store.stock = raw["stock"]
        store.reserved = raw["reserved"]
        store.coupons = {key: _coupon(item) for key, item in raw["coupons"].items()}
        store.used_coupons = raw["used_coupons"]
        store.payments = {key: _payment(item) for key, item in raw["payments"].items()}
        store.refunds = {key: [_refund(item) for item in rows] for key, rows in raw["refunds"].items()}
        store.points = raw["points"]
        store.audit = raw["audit"]
        return store
