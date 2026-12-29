"""Loading products and coupons from CSV files that suppliers and marketing send."""

import csv
import io
from dataclasses import dataclass, field

from tinyshop.clock import parse_utc
from tinyshop.coupons import Coupons
from tinyshop.models import Coupon, Product
from tinyshop.store import Store

PRODUCT_HEADER = ["sku", "name", "unit_cents", "weight_grams"]
COUPON_HEADER = ["code", "percent", "expires_at"]


@dataclass
class ImportResult:
    imported: int = 0
    errors: list[tuple[int, str]] = field(default_factory=list)  # line number, reason


def _rows(text: str, header: list[str]) -> list[tuple[int, list[str]]]:
    """The data rows with their line numbers. A file with the wrong header is refused outright."""
    reader = csv.reader(io.StringIO(text))
    if next(reader, None) != header:
        raise ValueError(f"the first line must be {','.join(header)}")
    return [(reader.line_num, row) for row in reader]


def import_products(text: str, store: Store) -> ImportResult:
    result = ImportResult()
    for line, row in _rows(text, PRODUCT_HEADER):
        if len(row) != len(PRODUCT_HEADER):
            result.errors.append((line, "wrong number of fields"))
            continue
        sku, name, unit_cents, grams = row
        try:
            product = Product(sku, name, int(unit_cents), int(grams))
        except ValueError as problem:
            result.errors.append((line, str(problem)))
            continue
        if product.unit_cents < 0 or product.weight_grams < 0:
            result.errors.append((line, "a price or weight is never negative"))
            continue
        store.products[sku] = product
        result.imported += 1
    return result


def import_coupons(text: str, coupons: Coupons) -> ImportResult:
    result = ImportResult()
    for line, row in _rows(text, COUPON_HEADER):
        if len(row) != len(COUPON_HEADER):
            result.errors.append((line, "wrong number of fields"))
            continue
        code, percent, expires_at = row
        try:
            coupons.add(Coupon(code, int(percent), parse_utc(expires_at)))
        except ValueError as problem:
            result.errors.append((line, str(problem)))
            continue
        result.imported += 1
    return result
