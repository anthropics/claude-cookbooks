from datetime import UTC, datetime

from tinyshop import reports
from tinyshop.models import Payment


def test_orders_csv_has_a_row_per_order(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "tea", 2)
    lines = reports.orders_csv(shop.store.orders.values()).splitlines()
    assert lines[0] == "order_id,customer_id,status,created_at,units"
    assert lines[1].startswith("o1,alice,open,")


def test_backlog_summary(shop):
    order = shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "tea", 2)
    assert reports.backlog_summary([order]) == {"orders": 1, "units": 2}


def test_revenue_is_cut_at_utc_midnight():
    late = Payment("o1", 100, datetime(2026, 3, 2, 23, 59, tzinfo=UTC))
    early = Payment("o2", 250, datetime(2026, 3, 3, 0, 1, tzinfo=UTC))
    assert reports.revenue_by_day([late, early]) == {"2026-03-02": 100, "2026-03-03": 250}


def test_top_skus(shop):
    shop.book.new_order("o1", "alice")
    shop.book.add_item("o1", "tea", 2)
    shop.book.add_item("o1", "mug", 2)
    shop.book.add_item("o1", "kettle", 5)
    assert reports.top_skus(shop.store.orders.values(), 2) == [("kettle", 5), ("mug", 2)]
