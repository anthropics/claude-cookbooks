from tinyshop.app import checkout


def test_payment_email_and_opt_out(shop):
    for order_id, customer in (("o1", "alice"), ("o2", "bob")):
        shop.book.new_order(order_id, customer)
        shop.book.add_item(order_id, "tea", 1)
        checkout(shop, customer, order_id)
    customers = [email.to for email in shop.notifier.outbox if email.subject == "Thank you"]
    assert customers == ["alice@example.com"]


def test_digest_lists_what_waits(shop):
    assert shop.notifier.digest([]) is None
    order = shop.book.new_order("o1", "alice")
    assert shop.notifier.digest([order]).subject == "1 to ship"
