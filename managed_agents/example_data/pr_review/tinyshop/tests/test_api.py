from tinyshop.api import handle


def test_status_codes(shop):
    alice, bob, sam = (shop.store.users[name] for name in ("alice", "bob", "sam"))
    shop.book.new_order("o1", "alice")
    assert handle(shop, alice, "get_order", {"order_id": "o1"})[0] == 200
    assert handle(shop, bob, "get_order", {"order_id": "o1"})[0] == 403
    assert handle(shop, alice, "get_order", {"order_id": "nope"})[0] == 404
    assert handle(shop, alice, "add_item", {"order_id": "o1", "sku": "tea", "quantity": 0})[0] == 400
    assert handle(shop, alice, "export_orders", {})[0] == 403
    assert handle(shop, sam, "export_orders", {})[0] == 200


def test_order_flow(shop):
    alice = shop.store.users["alice"]
    shop.book.new_order("o1", "alice")
    assert handle(shop, alice, "add_item", {"order_id": "o1", "sku": "mug", "quantity": 2})[0] == 200
    status, body = handle(shop, alice, "shipping_quote", {"order_id": "o1", "country": "NL"})
    assert (status, body["postage_cents"]) == (200, 900)
    assert handle(shop, alice, "pay", {"order_id": "o1"}) == (200, {"order_id": "o1", "total_cents": 1944})
    assert handle(shop, alice, "list_orders", {}) == (200, {"orders": ["o1"], "next": None})
