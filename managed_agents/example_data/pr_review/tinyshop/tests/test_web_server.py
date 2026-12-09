"""The page's server, spoken to directly."""

import json
import urllib.request
from urllib.error import HTTPError


def post(url: str, action: str, params: object, user: str = "alice") -> tuple[int, dict]:
    request = urllib.request.Request(
        f"{url}api/{action}", data=json.dumps(params).encode(), headers={"X-User": user}, method="POST"
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.load(response)
    except HTTPError as answer:
        return answer.code, json.load(answer)


def test_page_and_health(live_shop):
    with urllib.request.urlopen(live_shop.url) as response:
        assert "<h1>tinyshop</h1>" in response.read().decode()
    with urllib.request.urlopen(f"{live_shop.url}healthz") as response:
        assert response.read() == b"ok"


def test_status_codes(live_shop):
    url = live_shop.url
    assert post(url, "users", {}, user="")[0] == 200
    assert post(url, "whoami", {}, user="mallory") == (403, {"error": "sign in first"})
    assert post(url, "catalog", [])[0] == 400
    assert post(url, "no_such_action", {})[0] == 404
    assert post(url, "order", {"order_id": "o004"})[0] == 403
    assert post(url, "new_order", {}, user="sam")[0] == 403
    assert post(url, "apply_coupon", {"order_id": "o006", "code": "spring5"}) == (
        400, {"error": "this coupon has expired"}
    )
    assert live_shop.shop.store.metrics["internal_errors"] == 0


def test_order_summary(live_shop):
    status, body = post(live_shop.url, "order", {"order_id": "o005"})
    assert status == 200
    assert body["lines"] == [{"sku": "tea", "name": "Green tea", "quantity": 12, "unit_cents": 500, "line_cents": 6000}]
    assert (body["goods_cents"], body["discount_cents"], body["tax_cents"], body["total_cents"]) == (6000, 300, 456, 6156)
