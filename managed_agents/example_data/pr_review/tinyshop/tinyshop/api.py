"""The way in. Each action takes the shop, the signed-in user and a dict of parameters, and returns a
dict. `handle` turns what goes wrong into a status code."""

from collections.abc import Callable

from tinyshop import importer, reports, shipping
from tinyshop.app import Shop, checkout
from tinyshop.inventory import OutOfStock
from tinyshop.models import Order, User
from tinyshop.pagination import page
from tinyshop.permissions import is_staff, require_staff
from tinyshop.pricing import goods_cents, quote


def _order_body(shop: Shop, order: Order) -> dict:
    price = quote(order, shop.coupons, shop.settings)
    return {
        "order_id": order.order_id,
        "status": order.status,
        "items": [[item.sku, item.quantity, item.unit_cents] for item in order.items],
        "notes": list(order.notes),
        "total_cents": price.total_cents,
    }


def get_order(shop: Shop, viewer: User, params: dict) -> dict:
    return _order_body(shop, shop.book.get_order(viewer, params["order_id"]))


def list_orders(shop: Shop, viewer: User, params: dict) -> dict:
    """The viewer's own orders, a page at a time."""
    limit = int(params.get("limit", shop.settings.page_size))
    orders, cursor = page(shop.book.list_for_customer(viewer.user_id), params.get("after"), limit)
    return {"orders": [order.order_id for order in orders], "next": cursor}


def add_item(shop: Shop, viewer: User, params: dict) -> dict:
    order = shop.book.get_order(viewer, params["order_id"])
    unit_cents = params.get("unit_cents")
    if unit_cents is not None:
        require_staff(viewer)
    shop.book.add_item(order.order_id, params["sku"], int(params["quantity"]), unit_cents)
    return _order_body(shop, order)


def pay(shop: Shop, viewer: User, params: dict) -> dict:
    order = shop.book.get_order(viewer, params["order_id"])
    price = checkout(shop, viewer.user_id, order.order_id)
    return {"order_id": order.order_id, "total_cents": price.total_cents}


def cancel(shop: Shop, viewer: User, params: dict) -> dict:
    shop.book.cancel(viewer, params["order_id"])
    return {"order_id": params["order_id"], "status": "cancelled"}


def refund(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    done = shop.payments.refund(params["order_id"], int(params["amount_cents"]), params["reason"])
    return {"order_id": done.order_id, "amount_cents": done.amount_cents}


def ship(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    return {"unknown": shipping.mark_shipped(shop.book, viewer.user_id, params["order_ids"])}


def shipping_quote(shop: Shop, viewer: User, params: dict) -> dict:
    order = shop.book.get_order(viewer, params["order_id"])
    goods = goods_cents(order)
    grams = shipping.weight_grams(order, shop.catalog)
    postage = shipping.postage_cents(grams, params["country"], goods, params.get("flags", ()))
    return {"postage_cents": postage, "insurance_cents": shipping.insurance_cents(goods)}


def backlog(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    return reports.backlog_summary(shop.book.awaiting_shipment())


def send_digest(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    return {"sent": shop.notifier.digest(shop.book.awaiting_shipment()) is not None}


def export_orders(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    return {"csv": reports.orders_csv(shop.store.orders.values())}


def export_refunds(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    rows = [refund for refunds in shop.store.refunds.values() for refund in refunds]
    return {"csv": reports.refunds_csv(rows)}


def import_products(shop: Shop, viewer: User, params: dict) -> dict:
    require_staff(viewer)
    result = importer.import_products(params["csv"], shop.store)
    return {"imported": result.imported, "errors": result.errors}


def whoami(shop: Shop, viewer: User, params: dict) -> dict:
    return {"user_id": viewer.user_id, "staff": is_staff(viewer)}


ACTIONS: dict[str, Callable[[Shop, User, dict], dict]] = {
    "get_order": get_order,
    "list_orders": list_orders,
    "add_item": add_item,
    "pay": pay,
    "cancel": cancel,
    "refund": refund,
    "ship": ship,
    "shipping_quote": shipping_quote,
    "backlog": backlog,
    "send_digest": send_digest,
    "export_orders": export_orders,
    "export_refunds": export_refunds,
    "import_products": import_products,
    "whoami": whoami,
}


def handle(shop: Shop, viewer: User, action: str, params: dict) -> tuple[int, dict]:
    if action not in ACTIONS:
        return 404, {"error": f"no such action {action!r}"}
    try:
        return 200, ACTIONS[action](shop, viewer, params)
    except PermissionError as problem:
        return 403, {"error": str(problem)}
    except OutOfStock as problem:
        return 409, {"error": f"not enough {problem} in stock"}
    except KeyError as problem:
        return 404, {"error": f"unknown id {problem}"}
    except ValueError as problem:
        return 400, {"error": str(problem)}
    except Exception:  # noqa: BLE001
        shop.store.metrics["internal_errors"] += 1
        return 500, {"error": "internal error"}
