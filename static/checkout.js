document.addEventListener("DOMContentLoaded", async () => {
  const { esc, fmt, api, renderCart } = window.Shopora;

  const emptyEl = document.getElementById("checkoutEmpty");
  const layoutEl = document.getElementById("checkoutLayout");
  const itemsEl = document.getElementById("checkoutItems");
  const confirmEl = document.getElementById("orderConfirmation");
  const form = document.getElementById("checkoutForm");
  const errorBox = document.getElementById("checkoutError");
  const placeBtn = document.getElementById("placeOrderBtn");

  function showError(msg) {
    if (!msg) {
      errorBox.hidden = true;
      errorBox.textContent = "";
      return;
    }
    errorBox.textContent = msg;
    errorBox.hidden = false;
  }

  async function loadSummary() {
    const cart = await api("/api/cart", { method: "GET" });
    renderCart(cart);
    if (!cart.items || cart.items.length === 0) {
      emptyEl.hidden = false;
      layoutEl.hidden = true;
      return;
    }
    emptyEl.hidden = true;
    layoutEl.hidden = false;
    itemsEl.innerHTML = cart.items
      .map(
        (item) => `
      <div class="summary-item">
        <div class="summary-item-left">
          <img src="${esc(item.image)}" alt="${esc(item.name)}">
          <div>
            <div style="font-weight:700">${esc(item.name)}</div>
            <div class="muted" style="font-size:0.8rem">Qty ${item.quantity} &times; ${fmt(item.price)}</div>
          </div>
        </div>
        <strong>${fmt(item.line_total)}</strong>
      </div>`
      )
      .join("");

    document.getElementById("coSubtotal").textContent = fmt(cart.subtotal);
    document.getElementById("coShipping").textContent = cart.shipping === 0 ? "Free" : fmt(cart.shipping);
    document.getElementById("coTax").textContent = fmt(cart.tax);
    document.getElementById("coTotal").textContent = fmt(cart.total);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    placeBtn.disabled = true;
    placeBtn.textContent = "Placing order...";

    try {
      const data = await api("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          full_name: document.getElementById("fullName").value.trim(),
          email: document.getElementById("email").value.trim(),
          address: document.getElementById("address").value.trim(),
          city: document.getElementById("city").value.trim(),
          postal_code: document.getElementById("postalCode").value.trim(),
          country: document.getElementById("country").value.trim(),
          card_number: document.getElementById("cardNumber").value.trim(),
        }),
      });

      const o = data.order;
      layoutEl.hidden = true;
      confirmEl.hidden = false;
      confirmEl.innerHTML = `
        <div class="confirm-icon">&#10003;</div>
        <h1>Order Confirmed!</h1>
        <p class="muted">Thank you, ${esc(o.full_name)}. Order <strong>${esc(o.order_number)}</strong> has been placed.</p>
        <div style="text-align:left;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:1.1rem;margin-top:1.25rem">
          <div class="summary-row"><span>Shipping to</span><span>${esc(o.address)}, ${esc(o.city)}, ${esc(o.country)}</span></div>
          <div class="summary-row"><span>Payment method</span><span>Card ending in ${esc(o.card_last4)}</span></div>
          <div class="summary-row summary-total" style="margin-bottom:0"><span>Total paid</span><span>${fmt(o.total)}</span></div>
        </div>
        <div class="confirm-actions">
          <a href="/orders" class="btn btn-primary">View Order History</a>
          <a href="/" class="btn btn-secondary">Continue Shopping</a>
        </div>`;

      window.Shopora.refreshCart();
    } catch (err) {
      showError(err.message);
      placeBtn.disabled = false;
      placeBtn.textContent = "Place Order";
    }
  });

  try {
    await loadSummary();
  } catch (err) {
    showError(err.message);
  }
});
