"""Money in and money back."""

from tinyshop.clock import Clock
from tinyshop.models import Payment, Refund
from tinyshop.store import Store


class Payments:
    def __init__(self, store: Store, clock: Clock) -> None:
        self._store = store
        self._clock = clock

    def capture(self, order_id: str, amount_cents: int) -> Payment:
        if amount_cents < 0:
            raise ValueError("cannot capture a negative amount")
        if order_id in self._store.payments:
            raise ValueError("this order was paid before")
        payment = Payment(order_id, amount_cents, self._clock.now())
        self._store.payments[order_id] = payment
        return payment

    def refunded_cents(self, order_id: str) -> int:
        return sum(refund.amount_cents for refund in self._store.refunds.get(order_id, []))

    def refund(self, order_id: str, amount_cents: int, reason: str) -> Refund:
        """Give back part or all of what was captured for an order."""
        if amount_cents < 1:
            raise ValueError("refund at least one cent")
        captured = self._store.payments[order_id].amount_cents
        if amount_cents > captured - self.refunded_cents(order_id):
            raise ValueError("more than is left to refund")
        refund = Refund(order_id, amount_cents, reason, self._clock.now())
        self._store.refunds.setdefault(order_id, []).append(refund)
        return refund
