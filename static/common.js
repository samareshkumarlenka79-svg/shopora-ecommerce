window.Shopora = (() => {
  const escMap = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  };

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => escMap[ch]);
  }

  function fmt(amount) {
    return `$${Number(amount || 0).toFixed(2)}`;
  }

  function toast(message, isError = false) {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const el = document.createElement("div");
    el.className = `toast${isError ? " error" : ""}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
      el.remove();
    }, 3000);
  }

  async function api(url, options = {}) {
    const headers = Object.assign(
      { "Content-Type": "application/json" },
      options.headers || {}
    );
    const res = await fetch(url, {
      credentials: "same-origin",
      ...options,
      headers,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  const cartDrawer = document.getElementById("cartDrawer");
  const cartBackdrop = document.getElementById("cartBackdrop");

  function openCart() {
    if (!cartDrawer || !cartBackdrop) return;
    cartDrawer.hidden = false;
    cartBackdrop.hidden = false;
    document.body.style.overflow = "hidden";
    refreshCart();
  }

  function closeCart() {
    if (!cartDrawer || !cartBackdrop) return;
    cartDrawer.hidden = true;
    cartBackdrop.hidden = true;
    document.body.style.overflow = "";
  }

  function renderCart(cart) {
    const countEl = document.getElementById("navCartCount");
    if (countEl) countEl.textContent = String(cart.item_count || 0);

    const itemsEl = document.getElementById("cartItemsContainer");
    const subtotalEl = document.getElementById("cartSubtotal");
    const shippingEl = document.getElementById("cartShipping");
    const taxEl = document.getElementById("cartTax");
    const totalEl = document.getElementById("cartTotal");
    const checkoutBtn = document.getElementById("checkoutBtn");
    const shippingText = document.getElementById("shippingText");
    const shippingFill = document.getElementById("shippingFill");

    if (!itemsEl) return;

    const threshold = cart.free_shipping_threshold || 100;
    const progress = Math.min(100, (Number(cart.subtotal || 0) / threshold) * 100);
    if (shippingFill) shippingFill.style.width = `${progress}%`;
    if (shippingText) {
      if (cart.subtotal === 0) {
        shippingText.textContent = `Free shipping on orders over ${fmt(threshold)}.`;
      } else if (cart.free_shipping_remaining > 0) {
        shippingText.textContent = `Add ${fmt(cart.free_shipping_remaining)} more for free shipping.`;
      } else {
        shippingText.textContent = "You unlocked free standard shipping!";
      }
    }

    if (!cart.items || cart.items.length === 0) {
      itemsEl.innerHTML = `<div class="cart-empty"><p>Your cart is empty.</p><p class="muted">Add a product to get started.</p></div>`;
      if (checkoutBtn) {
        checkoutBtn.style.pointerEvents = "none";
        checkoutBtn.style.opacity = "0.5";
      }
    } else {
      if (checkoutBtn) {
        checkoutBtn.style.pointerEvents = "";
        checkoutBtn.style.opacity = "";
      }
      itemsEl.innerHTML = cart.items
        .map(
          (item) => `
        <div class="cart-item">
          <img src="${esc(item.image)}" alt="${esc(item.name)}">
          <div>
            <div class="cart-item-title">${esc(item.name)}</div>
            <div class="muted">${fmt(item.price)} each</div>
            <div class="cart-item-controls">
              <div class="qty-stepper">
                <button type="button" data-cart-dec="${item.product_id}" data-qty="${item.quantity - 1}" aria-label="Decrease quantity">&minus;</button>
                <span>${item.quantity}</span>
                <button type="button" data-cart-inc="${item.product_id}" data-qty="${item.quantity + 1}" aria-label="Increase quantity">+</button>
              </div>
              <span style="font-weight:700;font-size:0.9rem">${fmt(item.line_total)}</span>
              <button type="button" class="remove-link" data-cart-del="${item.product_id}">Remove</button>
            </div>
          </div>
        </div>`
        )
        .join("");
    }

    if (subtotalEl) subtotalEl.textContent = fmt(cart.subtotal);
    if (shippingEl) shippingEl.textContent = cart.shipping === 0 && cart.subtotal > 0 ? "Free" : fmt(cart.shipping);
    if (taxEl) taxEl.textContent = fmt(cart.tax);
    if (totalEl) totalEl.textContent = fmt(cart.total);
  }

  async function refreshCart() {
    try {
      const cart = await api("/api/cart", { method: "GET" });
      renderCart(cart);
      return cart;
    } catch {
      return null;
    }
  }

  async function addToCart(productId, quantity = 1, openDrawer = false) {
    try {
      const cart = await api("/api/cart", {
        method: "POST",
        body: JSON.stringify({ product_id: productId, quantity }),
      });
      renderCart(cart);
      toast("Added to cart");
      if (openDrawer) openCart();
      return cart;
    } catch (err) {
      toast(err.message, true);
      return null;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    refreshCart();

    const openBtn = document.getElementById("openCartBtn");
    const closeBtn = document.getElementById("closeCartBtn");
    if (openBtn) openBtn.addEventListener("click", openCart);
    if (closeBtn) closeBtn.addEventListener("click", closeCart);
    if (cartBackdrop) cartBackdrop.addEventListener("click", closeCart);

    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", async () => {
        try {
          await api("/api/auth/logout", { method: "POST" });
          window.location.href = "/";
        } catch (err) {
          toast(err.message, true);
        }
      });
    }

    const itemsEl = document.getElementById("cartItemsContainer");
    if (itemsEl) {
      itemsEl.addEventListener("click", async (e) => {
        const dec = e.target.closest("[data-cart-dec]");
        const inc = e.target.closest("[data-cart-inc]");
        const del = e.target.closest("[data-cart-del]");

        try {
          if (dec || inc) {
            const btn = dec || inc;
            const pid = Number(btn.dataset.cartDec || btn.dataset.cartInc);
            const qty = Number(btn.dataset.qty);
            const cart = await api(`/api/cart/${pid}`, {
              method: "PATCH",
              body: JSON.stringify({ quantity: qty }),
            });
            renderCart(cart);
          } else if (del) {
            const pid = Number(del.dataset.cartDel);
            const cart = await api(`/api/cart/${pid}`, { method: "DELETE" });
            renderCart(cart);
            toast("Removed from cart");
          }
        } catch (err) {
          toast(err.message, true);
        }
      });
    }
  });

  return { esc, fmt, toast, api, refreshCart, renderCart, addToCart, openCart, closeCart };
})();
