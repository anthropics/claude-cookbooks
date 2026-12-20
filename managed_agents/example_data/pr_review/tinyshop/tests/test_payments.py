import pytest
from tinyshop.app import checkout


def test_checkout_captures_the_total(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "mug", 1)
    price = checkout(shop, "alice", "o1")
    assert shop.store.payments["o1"].amount_cents == price.total_cents == 972
    assert shop.book.find("o1").status == "paid"


def test_a_failed_checkout_leaves_no_trace(shop):
    shop.book.new_order("o1", "alice")
    with pytest.raises(ValueError):
        checkout(shop, "alice", "o1")
    assert shop.store.payments == {}
    assert shop.book.find("o1").status == "open"


def test_cannot_refund_more_than_was_captured(shop):
    shop.payments.capture("o1", 1000)
    with pytest.raises(ValueError):
        shop.payments.refund("o1", 1001, "too much")
    assert shop.payments.refund("o1", 400, "scratched").amount_cents == 400
