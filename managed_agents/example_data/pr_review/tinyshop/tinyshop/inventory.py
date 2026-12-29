"""Stock on the shelf and stock held for orders."""

from tinyshop.events import EventBus
from tinyshop.store import Store


class OutOfStock(Exception):
    """There are fewer units free than the order asks for."""


class Inventory:
    def __init__(self, store: Store) -> None:
        self._store = store

    def receive(self, sku: str, units: int) -> None:
        if units < 1:
            raise ValueError("receive at least one unit")
        self._store.stock[sku] = self.available(sku) + units

    def available(self, sku: str) -> int:
        return self._store.stock.get(sku, 0)

    def reserve(self, order_id: str, sku: str, units: int) -> None:
        """Take units off the shelf and hold them for an order."""
        if units > self.available(sku):
            raise OutOfStock(sku)
        self._store.stock[sku] = self.available(sku) - units
        held = self._store.reserved.setdefault(order_id, {})
        held[sku] = held.get(sku, 0) + units

    def release(self, order_id: str) -> None:
        """Put everything held for an order back on the shelf."""
        for sku, units in self._store.reserved.pop(order_id, {}).items():
            self._store.stock[sku] = self.available(sku) + units

    def consume(self, order_id: str) -> None:
        """The order has left the building, so what was held for it is gone for good."""
        self._store.reserved.pop(order_id, None)

    def listen(self, bus: EventBus) -> None:
        """Follow what happens to orders, so that nobody has to remember to call us."""
        bus.subscribe("order.cancelled", self.on_cancelled)
        bus.subscribe("order.shipped", self.on_shipped)

    def on_cancelled(self, payload: dict) -> None:
        self.release(payload["order_id"])

    def on_shipped(self, payload: dict) -> None:
        self.consume(payload["order_id"])
