"""Loyalty points: one per full 100 cents captured."""

from tinyshop.store import Store

CENTS_PER_POINT = 100


class Loyalty:
    def __init__(self, store: Store) -> None:
        self._store = store

    def balance(self, customer_id: str) -> int:
        return self._store.points.get(customer_id, 0)

    def on_paid(self, payload: dict) -> None:
        earned = payload["amount_cents"] // CENTS_PER_POINT
        self._store.points[payload["customer_id"]] = self.balance(payload["customer_id"]) + earned
