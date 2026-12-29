from datetime import timedelta

from tinyshop.config import Settings
from tinyshop.models import Coupon
from tinyshop.pricing import bulk_rate, quote


def test_bulk_rate_steps_and_cap():
    settings = Settings()
    assert [bulk_rate(units, settings) for units in (9, 10, 25, 80)] == [0, 5, 10, 25]


def test_quote_taxes_after_the_discount(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "tea", 10)
    price = quote(shop.book.find("o1"), shop.coupons, shop.settings)
    assert (price.goods_cents, price.discount_cents, price.tax_cents) == (5000, 250, 380)
    assert price.total_cents == 5130


def test_coupon_adds_to_the_bulk_rate(shop):
    shop.coupons.add(Coupon("SPRING", 10, shop.clock.now() + timedelta(days=1)))
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "mug", 1)
    shop.book.apply_coupon("o1", "spring")
    assert quote(shop.book.find("o1"), shop.coupons, shop.settings).discount_cents == 90
