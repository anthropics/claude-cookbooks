"""Coupons: a percentage off, until a date, once per customer."""

from tinyshop.clock import Clock
from tinyshop.models import Coupon
from tinyshop.store import Store


def normalise(code: str) -> str:
    return code.strip().upper()


class Coupons:
    def __init__(self, store: Store, clock: Clock) -> None:
        self._store = store
        self._clock = clock

    def add(self, coupon: Coupon) -> None:
        if not 1 <= coupon.percent <= 100:
            raise ValueError("a coupon takes off between 1 and 100 percent")
        self._store.coupons[normalise(coupon.code)] = coupon

    def get(self, code: str) -> Coupon:
        return self._store.coupons[normalise(code)]

    def check(self, code: str, customer_id: str) -> Coupon:
        """The coupon, if this customer may use it now. Otherwise ValueError says why not."""
        wanted = normalise(code)
        if wanted not in self._store.coupons:
            raise ValueError("no such coupon")
        coupon = self._store.coupons[wanted]
        if coupon.expires_at <= self._clock.now():
            raise ValueError("this coupon has expired")
        if wanted in self._store.used_coupons.get(customer_id, []):
            raise ValueError("this coupon was used before")
        return coupon

    def redeem(self, code: str, customer_id: str) -> Coupon:
        coupon = self.check(code, customer_id)
        self._store.used_coupons.setdefault(customer_id, []).append(normalise(code))
        return coupon
