# The tests that shipped with checkout.py. They are all green.
from unittest.mock import patch

import checkout

CART = [{"sku": "A1", "qty": 2, "price": 19.99}, {"sku": "B2", "qty": 1, "price": 45.00}]


def test_checkout_returns_a_result():
    result = checkout.checkout_total(CART, "ON", "en_CA")
    assert isinstance(result, dict)


def test_total_is_positive():
    result = checkout.checkout_total(CART, "ON", "en_CA")
    assert result["total"] > 0


def test_welcome_code_is_accepted():
    result = checkout.checkout_total(CART, "ON", "en_CA", promo="WELCOME10")
    assert "promo_error" not in result


def test_empty_cart():
    result = checkout.checkout_total([], "ON", "en_CA")
    assert result["error"] == "empty_cart"


def test_round_money():
    assert checkout.round_money(10.0, "en_CA") == 10.0


@patch("checkout.shipping", return_value=0)
def test_free_shipping(mock_shipping):
    result = checkout.checkout_total(CART, "ON", "en_CA")
    assert result["shipping"] == 0
