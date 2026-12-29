import pytest
from tinyshop.app import build_shop, checkout
from tinyshop.store import Store


def test_a_failed_transaction_puts_everything_back(shop):
    with pytest.raises(RuntimeError), shop.store.transaction():
        shop.inventory.reserve("o1", "tea", 5)
        raise RuntimeError("boom")
    assert shop.inventory.available("tea") == 100
    assert shop.store.reserved == {}


def test_save_and_load(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "mug", 2)
    checkout(shop, "alice", "o1")
    again = build_shop(Store.load(shop.store.save()), clock=shop.clock)
    assert again.book.find("o1") == shop.book.find("o1")
    assert again.store.payments == shop.store.payments
    assert again.inventory.available("mug") == 98
