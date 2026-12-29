// The page's glue. Each click calls one action on the server, then the page redraws from what the
// server says. Money travels as whole cents and is only turned into euros for people to read.
const $ = (id) => document.getElementById(id);
const PAGE_SIZE = 5;
const state = { user: "", order: null, cursors: [null], pageIndex: 0, next: null };

function euros(cents) {
  const sign = cents < 0 ? "-" : "";
  const whole = Math.floor(Math.abs(cents) / 100);
  return `${sign}€${whole}.${String(Math.abs(cents) % 100).padStart(2, "0")}`;
}

// "12.3" or "12,30" is 1230 cents. Anything that is not a plain amount is null.
function centsFrom(text) {
  const match = /^\s*(\d+)(?:[.,](\d{1,2}))?\s*$/.exec(text);
  if (!match) return null;
  return Number(match[1]) * 100 + Number((match[2] || "0").padEnd(2, "0"));
}

async function call(action, params = {}) {
  const response = await fetch(`/api/${action}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-User": state.user },
    body: JSON.stringify(params),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || `failed with status ${response.status}`);
  return body;
}

function say(text, isError = false) {
  $("message").textContent = isError ? text : "";
  $("notice").textContent = isError ? "" : text;
}

function cell(row, text, numeric = false) {
  const td = row.insertCell();
  td.textContent = text;
  if (numeric) td.className = "num";
  return td;
}

// One click does one thing: the button stays disabled until the answer is back. A failure shows
// its reason, and the page is then redrawn from the server, which did not change.
async function act(button, work) {
  if (button.disabled) return;
  button.disabled = true;
  document.body.setAttribute("aria-busy", "true");
  say("");
  try {
    await work();
  } catch (error) {
    say(error.message, true);
  } finally {
    button.disabled = false;
    await refresh();
  }
}

function drawOrder(order) {
  state.order = order;
  const open = order?.status === "open";
  $("order-status").textContent = order
    ? `Order ${order.order_id} is ${order.status}.${order.coupon ? ` Coupon ${order.coupon}.` : ""}`
    : "No order open.";
  $("lines").replaceChildren();
  for (const line of order?.lines ?? []) {
    const row = $("lines").insertRow();
    cell(row, line.name);
    cell(row, String(line.quantity), true);
    cell(row, euros(line.unit_cents), true);
    cell(row, euros(line.line_cents), true);
  }
  $("totals").replaceChildren();
  if (order) {
    for (const [label, cents] of [["Goods", order.goods_cents], ["Discount", -order.discount_cents],
                                  ["Tax", order.tax_cents], ["Total", order.total_cents]]) {
      const row = $("totals").insertRow();
      cell(row, label);
      cell(row, "");
      cell(row, "");
      cell(row, euros(cents), true);
    }
  }
  for (const id of ["add-line", "coupon-form"]) {
    for (const control of $(id).elements) control.disabled = !open;
  }
  $("pay").disabled = !open;
  $("cancel").disabled = !(open || order?.status === "paid");
}

async function drawCatalog() {
  const { products } = await call("catalog");
  $("catalog").replaceChildren();
  const chosen = $("sku").value;
  $("sku").replaceChildren();
  for (const product of products) {
    const row = $("catalog").insertRow();
    cell(row, product.name);
    cell(row, euros(product.unit_cents), true);
    cell(row, String(product.stock), true);
    $("sku").add(new Option(product.name, product.sku));
  }
  if (chosen) $("sku").value = chosen;
}

async function drawMyOrders() {
  const { orders, next } = await call("list_orders", { limit: PAGE_SIZE, after: state.cursors[state.pageIndex] });
  state.next = next;
  const rows = await Promise.all(orders.map((id) => call("order", { order_id: id })));
  $("my-orders").replaceChildren();
  for (const order of rows) {
    const row = $("my-orders").insertRow();
    cell(row, order.order_id);
    cell(row, order.status);
    cell(row, euros(order.total_cents), true);
    const open = document.createElement("button");
    open.textContent = `Open ${order.order_id}`;
    open.onclick = () => act(open, async () => drawOrder(await call("order", { order_id: order.order_id })));
    row.insertCell().append(open);
  }
  $("prev-page").disabled = state.pageIndex === 0;
  $("next-page").disabled = next === null;
}

async function refresh() {
  document.body.setAttribute("aria-busy", "true");
  try {
    await drawCatalog();
    drawOrder(state.order ? await call("order", { order_id: state.order.order_id }) : null);
    await drawMyOrders();
  } catch (error) {
    say(error.message, true);
  } finally {
    document.body.setAttribute("aria-busy", "false");
  }
}

async function signIn(user) {
  state.user = user;
  state.order = null;
  state.cursors = [null];
  state.pageIndex = 0;
  say("");
  const me = await call("whoami");
  $("staff").hidden = !me.staff;
  $("export-out").textContent = "";
  await refresh();
}

$("user").onchange = () => signIn($("user").value);
$("new-order").onclick = () => act($("new-order"), async () => drawOrder(await call("new_order")));
$("add-line").onsubmit = (event) => {
  event.preventDefault();
  act(event.submitter, () => call("add_item", {
    order_id: state.order.order_id, sku: $("sku").value, quantity: Number($("quantity").value),
  }));
};
$("coupon-form").onsubmit = (event) => {
  event.preventDefault();
  act(event.submitter, async () => {
    await call("apply_coupon", { order_id: state.order.order_id, code: $("coupon").value });
    $("coupon").value = "";
  });
};
$("pay").onclick = () => act($("pay"), async () => {
  const paid = await call("pay", { order_id: state.order.order_id });
  say(`Paid ${euros(paid.total_cents)} for ${paid.order_id}.`);
});
$("cancel").onclick = () => act($("cancel"), () => call("cancel", { order_id: state.order.order_id }));
$("next-page").onclick = () => act($("next-page"), async () => {
  state.cursors[state.pageIndex + 1] = state.next;
  state.pageIndex += 1;
});
$("prev-page").onclick = () => act($("prev-page"), async () => { state.pageIndex -= 1; });
$("refund-form").onsubmit = (event) => {
  event.preventDefault();
  act(event.submitter, async () => {
    const cents = centsFrom($("refund-amount").value);
    if (!cents) throw new Error("Type an amount in euros, like 12.50.");
    const done = await call("refund", {
      order_id: $("refund-order").value.trim(), amount_cents: cents, reason: $("refund-reason").value,
    });
    say(`Refunded ${euros(done.amount_cents)} on ${done.order_id}.`);
  });
};
$("ship-form").onsubmit = (event) => {
  event.preventDefault();
  act(event.submitter, async () => {
    const ids = $("ship-ids").value.split(",").map((id) => id.trim()).filter(Boolean);
    const { unknown } = await call("ship", { order_ids: ids });
    say(unknown.length ? `Shipped the rest. Unknown: ${unknown.join(", ")}.` : `Shipped ${ids.join(", ")}.`);
  });
};
$("export").onclick = () => act($("export"), async () => {
  $("export-out").textContent = (await call("export_orders")).csv;
});

(async () => {
  const { users } = await call("users");
  for (const user of users) $("user").add(new Option(`${user.user_id} (${user.role})`, user.user_id));
  $("user").value = "alice";
  await signIn("alice");
})();
