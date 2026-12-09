import pytest
from tinyshop.inventory import OutOfStock


def test_reserve_and_release(shop):
    shop.inventory.reserve("o1", "tea", 30)
    assert shop.inventory.available("tea") == 70
    shop.inventory.release("o1")
    assert shop.inventory.available("tea") == 100


def test_cannot_reserve_more_than_there_is(shop):
    with pytest.raises(OutOfStock):
        shop.inventory.reserve("o1", "tea", 101)
    assert shop.inventory.available("tea") == 100
