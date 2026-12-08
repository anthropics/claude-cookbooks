"""A small shop that every test starts from, and the web page's live server and browser."""

import threading
from datetime import UTC, datetime
from typing import NamedTuple

import pytest
from tinyshop.app import Shop, build_shop
from tinyshop.clock import FixedClock
from tinyshop.models import Product, User
from tinyshop.web import serve

NOON = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)


@pytest.fixture
def shop() -> Shop:
    shop = build_shop(clock=FixedClock(NOON))
    for user in (
        User("alice", "customer", "alice@example.com"),
        User("bob", "customer", "bob@example.com", opted_out=True),
        User("carol", "courier", "carol@example.com"),
        User("sam", "staff", "sam@example.com"),
        User("ada", "admin", "ada@example.com"),
    ):
        shop.store.users[user.user_id] = user
    for product in (
        Product("tea", "Green tea", 500, 100),
        Product("mug", "Stone mug", 900, 350),
        Product("kettle", "Steel kettle", 4200, 1800),
    ):
        shop.catalog.add(product)
        shop.inventory.receive(product.sku, 100)
    return shop


# The web page (RULES.md rules 29 to 35): its server on a free port and a headless browser on it.
class LiveShop(NamedTuple):
    url: str
    shop: Shop


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "browser: uses the page in a real browser (Playwright and Chromium)")


@pytest.fixture
def live_shop():
    """The page's server on a free port, with the demo data fresh for each test."""
    server = serve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield LiveShop(f"http://127.0.0.1:{server.server_port}/", server.shop)
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        try:
            chromium = playwright.chromium.launch()
        except sync_api.Error as problem:
            pytest.skip(f"Chromium for Playwright is not installed: {problem.message.splitlines()[0]}")
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser, live_shop):
    """A headless Chromium page on the live shop, signed in as alice, with nothing left loading."""
    context = browser.new_context()
    opened = context.new_page()
    opened.goto(live_shop.url)
    opened.wait_for_selector("body[aria-busy=false]")
    yield opened
    context.close()
