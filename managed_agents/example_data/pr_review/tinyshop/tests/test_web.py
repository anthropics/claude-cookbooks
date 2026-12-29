"""The web page, used the way a person uses it."""

import pytest

pytestmark = pytest.mark.browser
expect = pytest.importorskip("playwright.sync_api").expect


def test_order_with_coupon_is_paid_at_the_total_shown(page, live_shop):
    page.get_by_role("button", name="Start a new order").click()
    expect(page.get_by_text("Order o009 is open.")).to_be_visible()
    page.get_by_label("Product", exact=True).select_option("mug")
    page.get_by_label("Quantity").fill("2")
    page.get_by_role("button", name="Add to order").click()
    page.get_by_label("Coupon code").fill("welcome10")
    page.get_by_role("button", name="Apply coupon").click()
    expect(page.get_by_text("Coupon WELCOME10.")).to_be_visible()
    expect(page.locator("#totals")).to_have_text("Goods€18.00Discount-€1.80Tax€1.30Total€17.50")
    page.get_by_role("button", name="Pay", exact=True).click()
    expect(page.get_by_role("status")).to_have_text("Paid €17.50 for o009.")
    assert live_shop.shop.store.payments["o009"].amount_cents == 1750


def test_a_refused_line_leaves_the_order_as_it_was(page, live_shop):
    page.get_by_role("button", name="Start a new order").click()
    page.get_by_label("Quantity").fill("2")
    page.get_by_role("button", name="Add to order").click()
    expect(page.locator("#lines tr")).to_have_count(1)
    page.get_by_label("Coupon code").fill("spring5")
    page.get_by_role("button", name="Apply coupon").click()
    expect(page.get_by_role("alert")).to_have_text("this coupon has expired")
    expect(page.locator("#lines tr")).to_have_count(1)
    expect(page.get_by_text("Order o009 is open.")).to_be_visible()
    expect(page.get_by_label("Coupon code")).to_be_enabled()
    assert live_shop.shop.store.orders["o009"].coupon_code is None


def test_a_double_click_starts_one_order(page, live_shop):
    page.get_by_role("button", name="Start a new order").dblclick()
    expect(page.get_by_text("Order o009 is open.")).to_be_visible()
    page.wait_for_selector("body[aria-busy=false]")
    assert len(live_shop.shop.store.orders) == 9


def test_paging_shows_each_order_once(page):
    rows = page.locator("#my-orders tr td:first-child")
    expect(rows).to_have_text(["o001", "o002", "o003", "o005", "o006"])
    expect(page.get_by_role("button", name="Previous page")).to_be_disabled()
    page.get_by_role("button", name="Next page").click()
    expect(rows).to_have_text(["o007", "o008"])
    expect(page.get_by_role("button", name="Next page")).to_be_disabled()
    page.get_by_role("button", name="Previous page").click()
    expect(rows).to_have_text(["o001", "o002", "o003", "o005", "o006"])


def test_staff_refund_ship_and_export(page, live_shop):
    expect(page.get_by_role("heading", name="Staff")).to_be_hidden()
    page.get_by_label("Signed in as").select_option("sam")
    page.get_by_label("Order to refund").fill("o001")
    page.get_by_label("Amount in euros").fill("1.5")
    page.get_by_label("Reason").fill("chipped")
    page.get_by_role("button", name="Refund").click()
    expect(page.get_by_role("status")).to_have_text("Refunded €1.50 on o001.")
    assert live_shop.shop.payments.refunded_cents("o001") == 150
    page.get_by_label("Orders to ship, comma separated").fill("o001, o999")
    page.get_by_role("button", name="Ship").click()
    expect(page.get_by_role("status")).to_have_text("Shipped the rest. Unknown: o999.")
    page.get_by_role("button", name="Export orders").click()
    expect(page.get_by_label("Exported orders")).to_contain_text("o001,alice,shipped,")
