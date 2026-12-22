document.addEventListener("DOMContentLoaded", () => {
  const { api } = window.Shopora;

  const tabs = document.querySelectorAll(".auth-tab");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const errorBox = document.getElementById("authError");
  const fillDemoBtn = document.getElementById("fillDemoBtn");

  function showError(msg) {
    if (!msg) {
      errorBox.hidden = true;
      errorBox.textContent = "";
      return;
    }
    errorBox.textContent = msg;
    errorBox.hidden = false;
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const mode = tab.dataset.tab;
      tabs.forEach((t) => {
        const active = t === tab;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", String(active));
      });
      loginForm.hidden = mode !== "login";
      registerForm.hidden = mode !== "register";
      showError("");
    });
  });

  document.querySelectorAll(".pw-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.target);
      if (!input) return;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });
  });

  if (fillDemoBtn) {
    fillDemoBtn.addEventListener("click", () => {
      document.getElementById("loginEmail").value = "demo@shopora.com";
      document.getElementById("loginPassword").value = "demo1234";
      showError("");
    });
  }

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    const btn = document.getElementById("loginSubmitBtn");
    btn.disabled = true;
    btn.textContent = "Signing in...";

    try {
      await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: document.getElementById("loginEmail").value.trim(),
          password: document.getElementById("loginPassword").value,
        }),
      });
      window.location.href = loginForm.dataset.next || "/";
    } catch (err) {
      showError(err.message);
      btn.disabled = false;
      btn.textContent = "Sign in";
    }
  });

  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    const btn = document.getElementById("registerSubmitBtn");
    btn.disabled = true;
    btn.textContent = "Creating account...";

    try {
      await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("regName").value.trim(),
          email: document.getElementById("regEmail").value.trim(),
          password: document.getElementById("regPassword").value,
        }),
      });
      window.location.href = registerForm.dataset.next || "/";
    } catch (err) {
      showError(err.message);
      btn.disabled = false;
      btn.textContent = "Create account";
    }
  });
});
