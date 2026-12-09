# Rules the code must keep

### Who may do what
1. A customer reads only their own orders. Staff and admins read any order. Nobody else reads any order.
2. Only staff and admins refund, import, or export data about more than one customer.

### Orders
3. A line's quantity is at least 1 and its unit price is never negative.
4. Merging line items never loses quantity.
5. Each order owns its data. Changing one order never changes another.
6. Every change of an order's status writes exactly one audit entry that names who did it.

### Money
7. Amounts are whole cents. A fraction of a cent rounds half up.
8. Ten or more units earn a bulk discount: 5 percent per full ten units, 25 percent at most.
9. A customer uses a coupon at most once, whatever the letter case. An expired coupon is refused.
10. A price change applies to every line added after it, however the price was changed.
11. Tax is charged once, on the goods after discounts.
12. The refunds on an order never add up to more than was captured for it.
13. A customer earns one loyalty point per full 100 cents captured.

### Stock
14. Stock never goes below zero. Cancelling an order gives back what it had reserved.
15. Work done inside `Store.transaction()` is all or nothing: when it fails, every table is as it was
    before. The metrics counters are the one exception.
16. Saving the store and loading it gives the same shop. Whatever worked before works after.

### Shipping
17. Shipping a batch never fails on an unknown order id. It reports the id.
18. A parcel of up to and including 500 g is small, up to and including 2000 g is medium, and above
    that it is large.
19. Goods worth 2500 cents or more ship at half price, and 5000 cents or more ship free.
20. Insurance costs 2 percent of the goods value before discounts.

### Messages
21. A customer who opted out gets no email of any kind.
22. One failing event handler never stops the others. Every handler that is subscribed when an event is
    published gets it exactly once.
23. No digest is sent when nothing is pending.

### Reports and files
24. A status reads as its plain lower-case word (open, paid, shipped, cancelled) wherever a person sees
    it: exports, audit entries and emails.
25. Times are timezone-aware and in UTC everywhere. A time without an offset is bad input.
26. An import never stops on a bad row and never takes part of one. It reports the line number and the
    reason, and carries on. A row with too few or too many fields is a bad row.
27. Paging through a list shows every order exactly once.

### API
28. Bad input answers 400, a forbidden action 403, an unknown id 404 and missing stock 409. None of
    these ever answers 500.

### The web page
`python -m tinyshop.web --port 8000` serves one page on 127.0.0.1 with the same demo data every time. The page
calls the API as JSON and says who is signed in with the `X-User` header.

29. Every amount on the page reads as euros with two decimals, and is exactly the amount the API gave.
30. An amount a person types is read to the cent, or refused before anything is sent.
31. A refused action shows why, and leaves the page as it was: the same person, order and page of orders.
32. One click does one thing. A second click while the first is still on its way does nothing.
33. Paging forward and back through a person's orders shows each order exactly once, in the order it was placed.
34. The staff panel shows only to staff and admins. The server checks every action anyway.
35. Every control has a label that a screen reader reads out.
