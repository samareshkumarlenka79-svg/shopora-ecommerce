document.addEventListener("DOMContentLoaded", () => {
  const { esc, fmt, api, addToCart, toast } = window.Shopora;

  const chipsEl = document.getElementById("categoryChips");
  const gridEl = document.getElementById("productGrid");
  const emptyEl = document.getElementById("emptyState");
  const countEl = document.getElementById("productCount");
  const headingEl = document.getElementById("catalogHeading");
  const searchInput = document.getElementById("searchInput");
  const sortSelect = document.getElementById("sortSelect");
  const resetBtn = document.getElementById("resetFiltersBtn");

  const modalBackdrop = document.getElementById("productModalBackdrop");
  const modalContent = document.getElementById("modalContent");
  const closeModalBtn = document.getElementById("closeModalBtn");

  let activeCategory = "all";
  let productsCache = [];
  let searchTimer = null;

  async function loadCategories() {
    try {
      const data = await api("/api/categories", { method: "GET" });
      const buttons = [
        `<button type="button" class="chip active" data-category="all">All</button>`,
        ...data.categories.map(
          (c) =>
            `<button type="button" class="chip" data-category="${esc(c.name)}">${esc(c.name)} (${c.count})</button>`
        ),
      ];
      chipsEl.innerHTML = buttons.join("");
    } catch {
      // Keep default All chip on transient error
    }
  }

  function renderProducts(products) {
    productsCache = products;
    countEl.textContent = `${products.length} product${products.length === 1 ? "" : "s"}`;
    headingEl.textContent = activeCategory === "all" ? "All Products" : activeCategory;

    if (products.length === 0) {
      gridEl.innerHTML = "";
      emptyEl.hidden = false;
      return;
    }

    emptyEl.hidden = true;
    gridEl.innerHTML = products
      .map((p) => {
        const badge = p.badge ? `<span class="badge-pill">${esc(p.badge)}</span>` : "";
        const compare = p.compare_price ? `<span class="compare-price">${fmt(p.compare_price)}</span>` : "";
        const disabled = p.stock <= 0 ? "disabled" : "";
        const btnLabel = p.stock <= 0 ? "Sold out" : "Add";
        return `
        <article class="product-card">
          <div class="product-media" data-open-product="${p.id}">
            ${badge}
            <img src="${esc(p.image)}" alt="${esc(p.name)}">
          </div>
          <div class="product-body">
            <div class="product-top">
              <span>${esc(p.category)}</span>
              <span class="rating">&#9733; ${p.rating.toFixed(1)} (${p.review_count})</span>
            </div>
            <h3 class="product-title" data-open-product="${p.id}">${esc(p.name)}</h3>
            <p class="product-desc">${esc(p.description)}</p>
            <div class="product-footer">
              <div class="price-group">
                <span class="price">${fmt(p.price)}</span>
                ${compare}
              </div>
              <button type="button" class="btn btn-primary btn-sm" data-add-id="${p.id}" ${disabled}>${btnLabel}</button>
            </div>
          </div>
        </article>`;
      })
      .join("");
  }

  async function loadProducts() {
    const params = new URLSearchParams();
    if (activeCategory !== "all") params.set("category", activeCategory);
    if (searchInput.value.trim()) params.set("q", searchInput.value.trim());
    params.set("sort", sortSelect.value);

    try {
      const data = await api(`/api/products?${params.toString()}`, { method: "GET" });
      renderProducts(data.products);
    } catch (err) {
      toast(err.message, true);
    }
  }

  function openModal(productId) {
    const p = productsCache.find((item) => item.id === productId);
    if (!p) return;

    const stockClass = p.stock <= 0 ? "out" : p.stock <= 5 ? "low" : "";
    const stockText =
      p.stock <= 0
        ? "Out of stock"
        : p.stock <= 5
        ? `Only ${p.stock} left in stock`
        : `In stock (${p.stock} available)`;

    const compare = p.compare_price
      ? `<span class="compare-price" style="font-size:1rem">${fmt(p.compare_price)}</span>`
      : "";

    modalContent.innerHTML = `
      <div>
        <img src="${esc(p.image)}" alt="${esc(p.name)}">
      </div>
      <div class="modal-info">
        <span class="muted" style="font-weight:700;text-transform:uppercase;font-size:0.76rem">${esc(p.category)}</span>
        <h2 id="modalTitle">${esc(p.name)}</h2>
        <div class="rating" style="margin-bottom:0.75rem">&#9733; ${p.rating.toFixed(1)} &middot; ${p.review_count} reviews</div>
        <div class="price-group" style="margin-bottom:0.85rem">
          <span class="price" style="font-size:1.45rem">${fmt(p.price)}</span>
          ${compare}
        </div>
        <p class="muted" style="margin:0 0 0.75rem">${esc(p.description)}</p>
        <div class="spec-list">
          ${p.specs.map((s) => `<span class="spec-pill">${esc(s)}</span>`).join("")}
        </div>
        <div class="stock-note ${stockClass}">${stockText}</div>
        <button type="button" class="btn btn-primary btn-block" id="modalAddBtn" data-id="${p.id}" ${p.stock <= 0 ? "disabled" : ""}>
          ${p.stock <= 0 ? "Out of stock" : "Add to Cart"}
        </button>
      </div>`;

    modalBackdrop.hidden = false;
    document.body.style.overflow = "hidden";

    const modalAdd = document.getElementById("modalAddBtn");
    if (modalAdd) {
      modalAdd.addEventListener("click", async () => {
        await addToCart(p.id, 1, true);
        closeModal();
      });
    }
  }

  function closeModal() {
    modalBackdrop.hidden = true;
    document.body.style.overflow = "";
  }

  chipsEl.addEventListener("click", (e) => {
    const chip = e.target.closest("[data-category]");
    if (!chip) return;
    activeCategory = chip.dataset.category;
    chipsEl.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === chip));
    loadProducts();
  });

  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadProducts, 200);
  });

  sortSelect.addEventListener("change", loadProducts);

  resetBtn.addEventListener("click", () => {
    activeCategory = "all";
    searchInput.value = "";
    sortSelect.value = "featured";
    chipsEl.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c.dataset.category === "all"));
    loadProducts();
  });

  gridEl.addEventListener("click", (e) => {
    const addBtn = e.target.closest("[data-add-id]");
    if (addBtn) {
      addToCart(Number(addBtn.dataset.addId), 1, false);
      return;
    }
    const openEl = e.target.closest("[data-open-product]");
    if (openEl) {
      openModal(Number(openEl.dataset.openProduct));
    }
  });

  closeModalBtn.addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", (e) => {
    if (e.target === modalBackdrop) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !modalBackdrop.hidden) closeModal();
  });

  loadCategories();
  loadProducts();
});
