from datetime import timedelta

import pytest
from tinyshop.models import Coupon


def test_a_coupon_works_once_per_customer(shop):
    shop.coupons.add(Coupon("SPRING", 10, shop.clock.now() + timedelta(days=1)))
    shop.coupons.redeem("SPRING", "alice")
    with pytest.raises(ValueError):
        shop.coupons.redeem(" spring ", "alice")
    shop.coupons.redeem("SPRING", "bob")


def test_an_expired_coupon_is_refused(shop):
    shop.coupons.add(Coupon("OLD", 10, shop.clock.now() - timedelta(days=1)))
    with pytest.raises(ValueError):
        shop.coupons.check("OLD", "alice")
