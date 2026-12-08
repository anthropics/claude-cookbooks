import pytest
from tinyshop.importer import import_coupons, import_products


def test_products_are_imported_and_bad_numbers_reported(shop):
    text = "sku,name,unit_cents,weight_grams\nsoap,Soap,300,90\nbrush,Brush,cheap,40\nbowl,Bowl,1200,600\n"
    result = import_products(text, shop.store)
    assert result.imported == 2
    assert [line for line, _ in result.errors] == [3]
    assert shop.catalog.price_of("bowl") == 1200


def test_the_header_must_match(shop):
    with pytest.raises(ValueError):
        import_products("name,sku\n", shop.store)


def test_coupons_are_imported(shop):
    text = "code,percent,expires_at\nMAY,15,2026-05-31T23:59:00+02:00\nBAD,150,2026-05-31T23:59:00+00:00\n"
    result = import_coupons(text, shop.coupons)
    assert result.imported == 1
    assert shop.coupons.check("may", "alice").percent == 15
