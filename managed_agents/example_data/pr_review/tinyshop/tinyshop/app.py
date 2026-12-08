"""Putting the shop together."""

from dataclasses import dataclass

from tinyshop.audit import AuditLog
from tinyshop.catalog import Catalog
from tinyshop.clock import Clock
from tinyshop.config import Settings
from tinyshop.coupons import Coupons
from tinyshop.events import ORDER_CANCELLED, ORDER_PAID, ORDER_SHIPPED, EventBus
from tinyshop.inventory import Inventory
from tinyshop.loyalty import Loyalty
from tinyshop.notifications import Notifier
from tinyshop.orders import OrderBook
from tinyshop.payments import Payments
from tinyshop.pricing import Quote, quote
from tinyshop.store import Store


@dataclass
class Shop:
    store: Store
    settings: Settings
    clock: Clock
    bus: EventBus
    catalog: Catalog
    inventory: Inventory
    coupons: Coupons
    audit: AuditLog
    book: OrderBook
    payments: Payments
    loyalty: Loyalty
    notifier: Notifier


def build_shop(
    store: Store | None = None, settings: Settings | None = None, clock: Clock | None = None
) -> Shop:
    store = store or Store()
    settings = settings or Settings()
    clock = clock or Clock()
    bus = EventBus()
    catalog = Catalog(store)
    inventory = Inventory(store)
    coupons = Coupons(store, clock)
    audit = AuditLog(store, clock)
    book = OrderBook(store, catalog, inventory, coupons, bus, audit, clock)
    payments = Payments(store, clock)
    loyalty = Loyalty(store)
    notifier = Notifier(store, settings)

    bus.subscribe(ORDER_PAID, notifier.on_paid)
    if not store.payments:
        bus.once(ORDER_PAID, notifier.first_sale)
    bus.subscribe(ORDER_PAID, loyalty.on_paid)
    bus.subscribe(ORDER_SHIPPED, notifier.on_shipped)
    bus.subscribe(ORDER_CANCELLED, notifier.on_cancelled)
    inventory.listen(bus)

    return Shop(
        store, settings, clock, bus, catalog, inventory, coupons, audit, book, payments, loyalty, notifier
    )


def checkout(shop: Shop, actor_id: str, order_id: str) -> Quote:
    """Price the order, take the money and mark it paid, all or nothing."""
    with shop.store.transaction():
        order = shop.book.find(order_id)
        if not order.items:
            raise ValueError("an empty order cannot be paid")
        price = quote(order, shop.coupons, shop.settings)
        shop.payments.capture(order_id, price.total_cents)
        shop.book.mark_paid(actor_id, order_id, price.total_cents)
        shop.store.metrics["checkouts"] += 1
    return price
