"""Emails. They pile up in the outbox, and another service sends them."""

from collections.abc import Iterable

from tinyshop.config import Settings
from tinyshop.models import Email, Order
from tinyshop.money import format_cents
from tinyshop.store import Store


class Notifier:
    def __init__(self, store: Store, settings: Settings) -> None:
        self._store = store
        self._settings = settings
        self.outbox: list[Email] = []

    def _deliver(self, user_id: str, subject: str, body: str) -> None:
        """Every email to a customer goes through here, so that opting out always holds."""
        user = self._store.users.get(user_id)
        if user is None or user.opted_out or not user.email:
            return
        self.outbox.append(Email(user.email, subject, body))

    def on_paid(self, payload: dict) -> None:
        amount = format_cents(payload["amount_cents"])
        self._deliver(
            payload["customer_id"], "Thank you", f"We received {amount} for {payload['order_id']}."
        )

    def on_shipped(self, payload: dict) -> None:
        order = self._store.orders[payload["order_id"]]
        body = f"Order {order.order_id} is now {order.status}."
        self._deliver(payload["customer_id"], "On its way", body)

    def on_cancelled(self, payload: dict) -> None:
        self._deliver(
            payload["customer_id"], "Cancelled", f"Order {payload['order_id']} was cancelled."
        )

    def first_sale(self, payload: dict) -> None:
        """A note to the team when the shop makes its first sale after opening."""
        body = f"First sale: {payload['order_id']}."
        self.outbox.append(Email(self._settings.staff_email, "We are in business", body))

    def digest(self, pending: Iterable[Order]) -> Email | None:
        """The morning list of orders that wait to be shipped, for the team."""
        if not pending:
            return None
        lines = [f"{order.order_id} ({order.customer_id})" for order in pending]
        email = Email(self._settings.staff_email, f"{len(lines)} to ship", "\n".join(lines))
        self.outbox.append(email)
        return email
