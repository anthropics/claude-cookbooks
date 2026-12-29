"""A small event bus. Parts of the shop tell each other what happened without importing each other."""

from collections.abc import Callable

Handler = Callable[[dict], None]

ORDER_PAID = "order.paid"
ORDER_SHIPPED = "order.shipped"
ORDER_CANCELLED = "order.cancelled"


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = {}
        self.failures: list[tuple[str, str]] = []

    def subscribe(self, name: str, handler: Handler) -> None:
        self._handlers.setdefault(name, []).append(handler)

    def unsubscribe(self, name: str, handler: Handler) -> None:
        self._handlers[name].remove(handler)

    def once(self, name: str, handler: Handler) -> None:
        """Subscribe a handler that hears the next event of this name and no other."""

        def one_shot(payload: dict) -> None:
            self.unsubscribe(name, one_shot)
            handler(payload)

        self.subscribe(name, one_shot)

    def publish(self, name: str, payload: dict) -> None:
        """Hand the payload to every subscribed handler, in the order they subscribed. A handler that
        raises is noted in failures and the rest still run."""
        for handler in list(self._handlers.get(name, [])):
            try:
                handler(payload)
            except Exception as problem:  # noqa: BLE001
                self.failures.append((name, repr(problem)))
