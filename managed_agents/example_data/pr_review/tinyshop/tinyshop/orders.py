"""Orders: what is in them and where they are in their life."""

from dataclasses import replace

from tinyshop.audit import AuditLog
from tinyshop.catalog import Catalog
from tinyshop.clock import Clock
from tinyshop.coupons import Coupons, normalise
from tinyshop.events import ORDER_CANCELLED, ORDER_PAID, ORDER_SHIPPED, EventBus
from tinyshop.inventory import Inventory
from tinyshop.models import LineItem, Order, User
from tinyshop.permissions import can_view
from tinyshop.store import Store


def merge_line_items(items: list[LineItem]) -> list[LineItem]:
    """One line per SKU and price, with the quantities added up."""
    merged: dict[tuple[str, int], LineItem] = {}
    for item in items:
        key = (item.sku, item.unit_cents)
        if key in merged:
            merged[key] = replace(merged[key], quantity=merged[key].quantity + item.quantity)
        else:
            merged[key] = item
    return list(merged.values())


class OrderBook:
    def __init__(
        self,
        store: Store,
        catalog: Catalog,
        inventory: Inventory,
        coupons: Coupons,
        bus: EventBus,
        audit: AuditLog,
        clock: Clock,
    ) -> None:
        self._store = store
        self._catalog = catalog
        self._inventory = inventory
        self._coupons = coupons
        self._bus = bus
        self._audit = audit
        self._clock = clock

    def new_order(self, order_id: str, customer_id: str) -> Order:
        if order_id in self._store.orders:
            raise ValueError("this order id is taken")
        order = Order(order_id, customer_id, self._clock.now())
        self._store.orders[order_id] = order
        return order

    def find(self, order_id: str) -> Order:
        return self._store.orders[order_id]

    def get_order(self, viewer: User, order_id: str) -> Order:
        order = self.find(order_id)
        if not can_view(viewer, order):
            raise PermissionError("not your order")
        return order

    def list_for_customer(self, customer_id: str) -> list[Order]:
        return [order for order in self._store.orders.values() if order.customer_id == customer_id]

    def awaiting_shipment(self) -> list[Order]:
        """Orders that are paid for and have not left yet."""
        return [order for order in self._store.orders.values() if order.status == "paid"]

    def _open(self, order_id: str) -> Order:
        order = self.find(order_id)
        if order.status != "open":
            raise ValueError("only an open order can change")
        return order

    def add_item(
        self, order_id: str, sku: str, quantity: int, unit_cents: int | None = None
    ) -> None:
        """Add units of a product at today's catalog price, or at a price staff agreed."""
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        if unit_cents is not None and unit_cents < 0:
            raise ValueError("a price is never negative")
        order = self._open(order_id)
        price = self._catalog.price_of(sku) if unit_cents is None else unit_cents
        self._inventory.reserve(order_id, sku, quantity)
        order.items = merge_line_items([*order.items, LineItem(sku, quantity, price)])

    def add_note(self, order_id: str, text: str) -> None:
        self.find(order_id).notes.append(text)

    def apply_coupon(self, order_id: str, code: str) -> None:
        order = self._open(order_id)
        if order.coupon_code is not None:
            raise ValueError("one coupon per order")
        self._coupons.redeem(code, order.customer_id)
        order.coupon_code = normalise(code)

    def _transition(self, order: Order, status: str, actor_id: str) -> None:
        """The one place a status changes, so that the audit log never misses a change."""
        self._audit.record(actor_id, order.order_id, f"{order.status} -> {status}")
        order.status = status

    def mark_paid(self, actor_id: str, order_id: str, amount_cents: int) -> None:
        order = self._open(order_id)
        self._transition(order, "paid", actor_id)
        payload = {
            "order_id": order_id,
            "customer_id": order.customer_id,
            "amount_cents": amount_cents,
        }
        self._bus.publish(ORDER_PAID, payload)

    def mark_shipped(self, actor_id: str, order_id: str) -> None:
        order = self.find(order_id)
        if order.status != "paid":
            raise ValueError("only a paid order ships")
        self._transition(order, "shipped", actor_id)
        self._bus.publish(ORDER_SHIPPED, {"order_id": order_id, "customer_id": order.customer_id})

    def cancel(self, actor: User, order_id: str) -> None:
        order = self.get_order(actor, order_id)
        if order.status not in ("open", "paid"):
            raise ValueError("too late to cancel")
        self._transition(order, "cancelled", actor.user_id)
        self._bus.publish(ORDER_CANCELLED, {"order_id": order_id, "customer_id": order.customer_id})
