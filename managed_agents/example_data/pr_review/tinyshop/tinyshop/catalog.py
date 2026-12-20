"""What the shop sells and what it costs."""

from dataclasses import replace

from tinyshop.models import Product
from tinyshop.store import Store


class Catalog:
    def __init__(self, store: Store) -> None:
        self._store = store

    def add(self, product: Product) -> None:
        """Add a product, or replace the one with the same SKU."""
        self._store.products[product.sku] = product

    def get(self, sku: str) -> Product:
        return self._store.products[sku]

    def price_of(self, sku: str) -> int:
        return self.get(sku).unit_cents

    def weight_of(self, sku: str) -> int:
        return self.get(sku).weight_grams

    def set_price(self, sku: str, unit_cents: int) -> None:
        if unit_cents < 0:
            raise ValueError("a price is never negative")
        self._store.products[sku] = replace(self.get(sku), unit_cents=unit_cents)
