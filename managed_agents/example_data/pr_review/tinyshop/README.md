# tinyshop

A small shop service: a catalog, stock, orders, coupons, payments, shipping, emails and reports.
Everything lives in memory in `tinyshop.store.Store`, which can be saved to JSON and loaded again.
`tinyshop.app.build_shop()` wires the parts together and `tinyshop.api.handle()` is the way in.

The rules the code must keep are in `RULES.md`.
