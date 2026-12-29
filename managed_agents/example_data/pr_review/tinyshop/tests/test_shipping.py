import pytest
from tinyshop import shipping
from tinyshop.app import checkout


def test_bands():
    assert [shipping.parcel_band(grams) for grams in (100, 1000, 3000)] == ["small", "medium", "large"]


def test_postage_depends_on_zone_and_goods():
    assert shipping.postage_cents(100, "nl", 1000) == 400
    assert shipping.postage_cents(100, "DE", 1000) == 800
    assert shipping.postage_cents(100, "US", 3000) == 800
    assert shipping.postage_cents(100, "US", 9000) == 0


def test_handling_flags():
    assert shipping.surcharge_cents("near", ("fragile",)) == 500
    with pytest.raises(ValueError):
        shipping.surcharge_cents("home", ("live animals",))


def test_unknown_ids_are_reported(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "tea", 1)
    checkout(shop, "alice", "o1")
    assert shipping.mark_shipped(shop.book, "sam", ["o1", "nope"]) == ["nope"]
    assert shop.book.find("o1").status == "shipped"
