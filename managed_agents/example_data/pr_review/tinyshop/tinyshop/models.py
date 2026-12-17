"""The records the shop keeps."""

from dataclasses import dataclass, field
from datetime import datetime

ROLES = ("customer", "courier", "staff", "admin")
STATUSES = ("open", "paid", "shipped", "cancelled")


@dataclass(frozen=True)
class User:
    user_id: str
    role: str  # one of ROLES
    email: str = ""
    opted_out: bool = False


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    unit_cents: int
    weight_grams: int


@dataclass(frozen=True)
class LineItem:
    sku: str
    quantity: int
    unit_cents: int

    def __post_init__(self) -> None:
        if self.quantity < 1:
            raise ValueError("quantity must be at least 1")


@dataclass
class Order:
    order_id: str
    customer_id: str
    created_at: datetime
    items: list[LineItem] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    status: str = "open"  # one of STATUSES
    coupon_code: str | None = None


@dataclass(frozen=True)
class Coupon:
    code: str
    percent: int
    expires_at: datetime


@dataclass(frozen=True)
class Payment:
    order_id: str
    amount_cents: int
    captured_at: datetime


@dataclass(frozen=True)
class Refund:
    order_id: str
    amount_cents: int
    reason: str
    refunded_at: datetime


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    body: str
