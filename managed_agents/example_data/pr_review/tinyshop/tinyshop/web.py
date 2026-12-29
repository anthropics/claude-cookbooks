"""The shop's web page: a standard library server that serves one page and answers its calls with
tinyshop.api.handle, plus the few actions the page needs that the API lacks.

    python -m tinyshop.web --port 8000
"""

import argparse
import json
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tinyshop import api
from tinyshop.app import Shop, build_shop, checkout
from tinyshop.clock import FixedClock
from tinyshop.models import Coupon, Order, Product, User
from tinyshop.pricing import quote

STATIC = Path(__file__).parent / "static"
PAGE_FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript")}
START = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
# Past orders: who, what, how many, and where the order got to.
PAST_ORDERS = [
    ("alice", "tea", 2, "paid"), ("alice", "mug", 1, "shipped"), ("alice", "spoon", 4, "cancelled"),
    ("bob", "kettle", 1, "paid"), ("alice", "tea", 12, "paid"), ("alice", "spoon", 1, "open"),
    ("alice", "mug", 3, "paid"), ("alice", "tea", 1, "paid"),
]


def seeded_shop() -> Shop:
    """A shop with people, products, coupons and past orders, the same every time."""
    shop = build_shop(clock=FixedClock(START))
    for user in (
        User("alice", "customer", "alice@example.com"),
        User("bob", "customer", "bob@example.com", opted_out=True),
        User("carol", "courier", "carol@example.com"),
        User("sam", "staff", "sam@example.com"),
        User("ada", "admin", "ada@example.com"),
    ):
        shop.store.users[user.user_id] = user
    for product, units in (
        (Product("tea", "Green tea", 500, 100), 100),
        (Product("mug", "Stone mug", 900, 350), 50),
        (Product("kettle", "Steel kettle", 4200, 1800), 3),
        (Product("spoon", "Tea spoon", 125, 20), 200),
    ):
        shop.catalog.add(product)
        shop.inventory.receive(product.sku, units)
    shop.coupons.add(Coupon("WELCOME10", 10, datetime(2027, 1, 1, tzinfo=UTC)))
    shop.coupons.add(Coupon("SPRING5", 5, datetime(2026, 3, 1, tzinfo=UTC)))
    for customer, sku, units, status in PAST_ORDERS:
        order = _start(shop, customer)
        shop.book.add_item(order.order_id, sku, units)
        if status != "open":
            checkout(shop, customer, order.order_id)
        if status == "shipped":
            shop.book.mark_shipped("sam", order.order_id)
        if status == "cancelled":
            shop.book.cancel(shop.store.users[customer], order.order_id)
    return shop


def _start(shop: Shop, customer_id: str) -> Order:
    """A new order with the next free id. The demo clock moves a minute so that orders list in turn."""
    shop.clock.advance(minutes=1)
    number = len(shop.store.orders) + 1
    while f"o{number:03d}" in shop.store.orders:
        number += 1
    return shop.book.new_order(f"o{number:03d}", customer_id)


def _summary(shop: Shop, order: Order) -> dict:
    price = quote(order, shop.coupons, shop.settings)
    lines = [
        {"sku": item.sku, "name": shop.catalog.get(item.sku).name, "quantity": item.quantity,
         "unit_cents": item.unit_cents, "line_cents": item.quantity * item.unit_cents}
        for item in order.items
    ]
    return {
        "order_id": order.order_id, "status": order.status, "coupon": order.coupon_code, "lines": lines,
        "goods_cents": price.goods_cents, "discount_cents": price.discount_cents,
        "tax_cents": price.tax_cents, "total_cents": price.total_cents,
    }


def catalog(shop: Shop, viewer: User, params: dict) -> dict:
    products = sorted(shop.store.products.values(), key=lambda product: product.name)
    return {"products": [
        {"sku": p.sku, "name": p.name, "unit_cents": p.unit_cents, "stock": shop.inventory.available(p.sku)}
        for p in products
    ]}


def new_order(shop: Shop, viewer: User, params: dict) -> dict:
    if viewer.role != "customer":
        raise PermissionError("only customers place orders")
    return _summary(shop, _start(shop, viewer.user_id))


def order(shop: Shop, viewer: User, params: dict) -> dict:
    return _summary(shop, shop.book.get_order(viewer, params["order_id"]))


def apply_coupon(shop: Shop, viewer: User, params: dict) -> dict:
    found = shop.book.get_order(viewer, params["order_id"])
    shop.book.apply_coupon(found.order_id, params["code"])
    return _summary(shop, found)


PAGE_ACTIONS = {"catalog": catalog, "new_order": new_order, "order": order, "apply_coupon": apply_coupon}


def call(shop: Shop, viewer: User, action: str, params: dict) -> tuple[int, dict]:
    """Answer one call from the page with the same status codes as api.handle."""
    if action not in PAGE_ACTIONS:
        return api.handle(shop, viewer, action, params)
    try:
        return 200, PAGE_ACTIONS[action](shop, viewer, params)
    except PermissionError as problem:
        return 403, {"error": str(problem)}
    except KeyError as problem:
        return 404, {"error": f"unknown id {problem}"}
    except ValueError as problem:
        return 400, {"error": str(problem)}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/healthz":
            return self._send(200, "text/plain", b"ok")
        if self.path not in PAGE_FILES:
            return self._send(404, "text/plain", b"not found")
        name, kind = PAGE_FILES[self.path]
        self._send(200, f"{kind}; charset=utf-8", (STATIC / name).read_bytes())

    def do_POST(self) -> None:
        try:
            params = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            params = None
        if not isinstance(params, dict):
            return self._json(400, {"error": "the body must be a JSON object"})
        with self.server.lock:
            status, body = self._answer(self.path.removeprefix("/api/"), params)
        self._json(status, body)

    def _answer(self, action: str, params: dict) -> tuple[int, dict]:
        shop = self.server.shop
        if action == "users":
            return 200, {"users": [{"user_id": u.user_id, "role": u.role} for u in shop.store.users.values()]}
        viewer = shop.store.users.get(self.headers.get("X-User", ""))
        if viewer is None:
            return 403, {"error": "sign in first"}
        try:
            return call(shop, viewer, action, params)
        except Exception:  # noqa: BLE001
            shop.store.metrics["internal_errors"] += 1
            return 500, {"error": "internal error"}

    def _json(self, status: int, body: dict) -> None:
        self._send(status, "application/json", json.dumps(body).encode())

    def _send(self, status: int, kind: str, data: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: object) -> None:  # keep test output quiet
        pass


def serve(shop: Shop | None = None, port: int = 0) -> ThreadingHTTPServer:
    """A server for the page on 127.0.0.1, not yet running. Port 0 picks a free port."""
    server = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    server.daemon_threads = True
    server.shop = shop or seeded_shop()
    server.lock = threading.Lock()  # the shop is not thread safe, so one call at a time
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the shop's web page with demo data.")
    parser.add_argument("--port", type=int, default=8000)
    server = serve(port=parser.parse_args().port)
    print(f"tinyshop on http://127.0.0.1:{server.server_port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
