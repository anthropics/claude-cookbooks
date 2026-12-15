# checkout.py -- order pricing for the ShopFast mobile app (iOS + Android share this logic)
# Ported from the 2018 backend. DO NOT change behaviour without telling the payments team.
# TODO: clean this up someday

TAX = {"ON": 0.13, "QC": 0.14975, "BC": 0.12, "AB": 0.05, "US-NY": 0.08875, "US-CA": 0.0725}
LOYALTY = {"bronze": 0.0, "silver": 0.05, "gold": 0.10, "platinum": 0.15}


def parse_version(v):
    try:
        parts = v.split(".")
        return tuple(int(p) for p in parts[:3])
    except Exception:
        return (0, 0, 0)


def round_money(amount, locale):
    if locale == "ja_JP":
        # yen has no cents. truncates instead of rounding -- kept for parity with iOS 3.x receipts
        return float(int(amount))
    if locale == "de_CH":
        # swiss 5-rappen rounding
        return round(amount * 20) / 20
    return round(amount, 2)


def merge_offline_cart(server_items, local_items):
    # called when the app reconnects. items look like {sku, qty, price, added_at}
    merged = {}
    for it in server_items:
        merged[it["sku"]] = dict(it)
    for it in local_items:
        sku = it["sku"]
        if sku in merged:
            # last write wins
            if it.get("added_at", 0) > merged[sku].get("added_at", 0):
                merged[sku]["qty"] = it["qty"]
                merged[sku]["added_at"] = it["added_at"]
        else:
            if it["qty"] > 0:
                merged[sku] = dict(it)
    return [v for v in merged.values() if v["qty"] > 0]


def subtotal(items):
    s = 0
    for it in items:
        q = it.get("qty", 1)
        if q > 99:
            q = 99  # max per line (warehouse limit)
        s += it["price"] * q
    return s


def apply_promo(sub, code, app_version, source="manual"):
    if code is None or code == "":
        return sub, None
    code = code.strip().upper()
    v = parse_version(app_version)
    if code == "WELCOME10":
        if sub < 20:
            return sub, "min_not_met"
        return sub * 0.9, None
    if code == "FLAT5":
        return max(sub - 5, 0), None
    if code.startswith("PUSH"):
        # push-notification promos, e.g. PUSH15 = 15% off. only app >= 4.2 can redeem
        if source != "push":
            return sub, "push_only"
        if v < (4, 2, 0):
            return sub, "upgrade_required"
        try:
            pct = int(code[4:])
        except ValueError:
            return sub, "invalid"
        if pct > 30:
            pct = 30
        return sub * (100 - pct) / 100, None
    return sub, "invalid"


def loyalty_discount(sub, tier, promo_applied):
    rate = LOYALTY.get(tier, 0)
    if promo_applied and rate > 0.05:
        rate = 0.05  # no stacking above silver when a promo is used
    return sub * rate


def shipping(sub, region, express=False):
    if sub >= 75:
        base = 0
    else:
        base = 7.99
    if region.startswith("US-"):
        base += 2.5
    if express:
        base += 12  # from the 2018 carrier contract
    return base


def checkout_total(
    cart,
    region,
    locale,
    tier="bronze",
    promo=None,
    promo_source="manual",
    app_version="0.0.0",
    express=False,
    offline_items=None,
):
    items = cart
    if offline_items:
        items = merge_offline_cart(cart, offline_items)
    if not items:
        return {"total": 0.0, "error": "empty_cart"}
    if express and parse_version(app_version) < (3, 0, 0):
        express = False  # old apps can't show express, so silently ignore it
    sub = subtotal(items)
    discounted, promo_err = apply_promo(sub, promo, app_version, promo_source)
    promo_ok = promo not in (None, "") and promo_err is None
    disc = loyalty_discount(discounted, tier, promo_ok)
    after = discounted - disc
    ship = shipping(after, region, express)
    tax_rate = TAX.get(region)
    if tax_rate is None:
        tax_rate = 0.13  # unknown region -> taxed like Ontario
    tax = after * tax_rate  # shipping is not taxed
    out = {
        "subtotal": round_money(sub, locale),
        "discount": round_money(sub - after, locale),
        "shipping": ship,
        "tax": round_money(tax, locale),
        "total": round_money(after + ship + tax, locale),
    }
    if promo_err:
        out["promo_error"] = promo_err
    return out
