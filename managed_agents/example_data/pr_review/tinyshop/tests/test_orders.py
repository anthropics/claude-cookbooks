import pytest
from tinyshop.models import LineItem
from tinyshop.orders import merge_line_items


def test_merge_adds_up_repeated_skus():
    merged = merge_line_items([LineItem("tea", 1, 500), LineItem("mug", 2, 900), LineItem("tea", 3, 500)])
    assert sorted((item.sku, item.quantity) for item in merged) == [("mug", 2), ("tea", 4)]


def test_owner_and_staff_can_read(shop):
    shop.book.new_order("o1", "alice")
    assert shop.book.get_order(shop.store.users["alice"], "o1").order_id == "o1"
    assert shop.book.get_order(shop.store.users["sam"], "o1").order_id == "o1"


def test_another_customer_is_refused(shop):
    shop.book.new_order("o1", "alice")
    with pytest.raises(PermissionError):
        shop.book.get_order(shop.store.users["bob"], "o1")


def test_add_item_uses_the_catalog_price(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "tea", 2)
    assert shop.book.find("o1").items == [LineItem("tea", 2, 500)]


def test_quantity_must_be_positive(shop):
    shop.book.new_order("o1", "alice")
    with pytest.raises(ValueError):
        shop.book.add_item("o1", "tea", 0)


def test_cancel_changes_the_status(shop):
    shop.book.new_order("o1", "alice")
    shop.book.cancel(shop.store.users["alice"], "o1")
    assert shop.book.find("o1").status == "cancelled"
    assert len(shop.audit.entries_for("o1")) == 1
