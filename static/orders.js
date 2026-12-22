document.addEventListener("DOMContentLoaded", async () => {
  const { esc, fmt, api } = window.Shopora;
  const listEl = document.getElementById("ordersList");

  try {
    const data = await api("/api/orders", { method: "GET" });
    if (!data.orders || data.orders.length === 0) {
      listEl.innerHTML = `
        <div class="empty-state">
          <h2>No orders yet</h2>
          <p>When you place an order, your receipts will appear here.</p>
          <a href="/" class="btn btn-primary">Start shopping</a>
        </div>`;
      return;
    }

    listEl.innerHTML = data.orders
      .map((o) => {
        const dt = new Date(o.created_at).toLocaleDateString(undefined, {
          year: "numeric",
          month: "short",
          day: "numeric",
        });
        return `
        <article class="order-card">
          <div class="order-header">
            <div>
              <strong>${esc(o.order_number)}</strong>
              <div class="muted" style="font-size:0.83rem">Placed ${esc(dt)} &middot; Card ending ${esc(o.card_last4)}</div>
            </div>
            <span class="status-badge">${esc(o.status)}</span>
          </div>
          <div class="order-items">
            ${o.items
              .map(
                (i) => `
              <div class="summary-item">
                <div class="summary-item-left">
                  <img src="${esc(i.image)}" alt="${esc(i.product_name)}">
                  <div>
                    <div style="font-weight:600">${esc(i.product_name)}</div>
                    <div class="muted" style="font-size:0.8rem">Qty ${i.quantity} &times; ${fmt(i.unit_price)}</div>
                  </div>
                </div>
                <strong>${fmt(i.line_total)}</strong>
              </div>`
              )
              .join("")}
          </div>
          <div class="order-footer">
            <span>Ship to: ${esc(o.address)}, ${esc(o.city)} ${esc(o.postal_code)}, ${esc(o.country)}</span>
            <strong style="color:#0f172a">Total: ${fmt(o.total)}</strong>
          </div>
        </article>`;
      })
      .join("");
  } catch (err) {
    listEl.innerHTML = `<div class="alert alert-error">${esc(err.message)}</div>`;
  }
});
