import pytest
from tinyshop.pagination import page


def test_pages_cover_everything_once(shop):
    for number in range(5):
        shop.book.new_order(f"o{number}", "alice")
        shop.clock.advance(minutes=1)
    seen, cursor = [], None
    while True:
        chunk, cursor = page(shop.book.list_for_customer("alice"), cursor, 2)
        seen += [order.order_id for order in chunk]
        if cursor is None:
            break
    assert seen == ["o0", "o1", "o2", "o3", "o4"]


def test_limit_must_be_positive():
    with pytest.raises(ValueError):
        page([], None, 0)
