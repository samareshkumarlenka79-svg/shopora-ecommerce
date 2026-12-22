from __future__ import annotations

import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "store.db"
SECRET_KEY_PATH = BASE_DIR / ".secret_key"

TAX_RATE = 0.08
FREE_SHIPPING_THRESHOLD = 100.0
STANDARD_SHIPPING = 9.99

GITHUB_REPO_URL = os.environ.get(
    "GITHUB_REPO_URL",
    "https://github.com/samareshkumarlenka79-svg/shopora-ecommerce",
).strip()


def load_secret_key() -> str:
    env_key = os.environ.get("SECRET_KEY", "").strip()
    if env_key:
        return env_key
    if SECRET_KEY_PATH.exists():
        stored = SECRET_KEY_PATH.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    generated = secrets.token_hex(32)
    SECRET_KEY_PATH.write_text(generated, encoding="utf-8")
    return generated


app = Flask(__name__)
app.config.update(
    SECRET_KEY=load_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() in ("1", "true"),
)


SEED_PRODUCTS: list[dict[str, Any]] = [
    {
        "slug": "aura-studio-headphones",
        "name": "Aura Studio Headphones",
        "category": "Audio",
        "price": 179.00,
        "compare_price": 229.00,
        "stock": 18,
        "rating": 4.8,
        "review_count": 312,
        "badge": "Best Seller",
        "description": (
            "Over-ear wireless headphones with adaptive active noise cancellation, "
            "40-hour battery life, and plush memory-foam cushions tuned for crisp studio detail."
        ),
        "specs": ["Bluetooth 5.3", "40h Battery", "USB-C Fast Charge", "Adaptive ANC"],
        "image": "/static/images/headphones.svg",
    },
    {
        "slug": "pulse-earbuds-pro",
        "name": "Pulse Earbuds Pro",
        "category": "Audio",
        "price": 89.00,
        "compare_price": 119.00,
        "stock": 30,
        "rating": 4.6,
        "review_count": 198,
        "badge": "Popular",
        "description": (
            "Compact true-wireless earbuds delivering balanced bass, dual-mic call clarity, "
            "and IPX5 sweat resistance inside a pocketable matte charging case."
        ),
        "specs": ["30h w/ Case", "IPX5 Rated", "Low Latency", "Transparency Mode"],
        "image": "/static/images/earbuds.svg",
    },
    {
        "slug": "chrono-smartwatch-s2",
        "name": "Chrono Smartwatch S2",
        "category": "Wearables",
        "price": 199.00,
        "compare_price": 249.00,
        "stock": 14,
        "rating": 4.9,
        "review_count": 264,
        "badge": "New",
        "description": (
            "Ultra-slim anodized aluminum smartwatch featuring an always-on AMOLED display, "
            "heart-rate & sleep tracking, built-in GPS, and 7-day battery endurance."
        ),
        "specs": ["AMOLED Display", "Built-in GPS", "7-Day Battery", "5 ATM Water"],
        "image": "/static/images/smartwatch.svg",
    },
    {
        "slug": "k75-mechanical-keyboard",
        "name": "K75 Mechanical Keyboard",
        "category": "Workspace",
        "price": 124.00,
        "compare_price": None,
        "stock": 22,
        "rating": 4.8,
        "review_count": 175,
        "badge": "Staff Pick",
        "description": (
            "Hot-swappable 75% gasket-mounted mechanical keyboard with tactile switches, "
            "PBT keycaps, rotary volume dial, and tri-mode wireless connectivity."
        ),
        "specs": ["Hot-Swappable", "PBT Keycaps", "Tri-Mode Wireless", "Gasket Mount"],
        "image": "/static/images/keyboard.svg",
    },
    {
        "slug": "precision-wireless-mouse",
        "name": "Arc Precision Mouse",
        "category": "Workspace",
        "price": 54.00,
        "compare_price": 69.00,
        "stock": 40,
        "rating": 4.7,
        "review_count": 143,
        "badge": None,
        "description": (
            "Ergonomic sculpted mouse with ultra-quiet clicks, magnetic fast scroll wheel, "
            "and multi-device switching for effortless all-day productivity."
        ),
        "specs": ["8000 DPI Sensor", "3-Device Sync", "USB-C Charge", "Quiet Clicks"],
        "image": "/static/images/mouse.svg",
    },
    {
        "slug": "lumen-desk-lamp",
        "name": "Lumen Architect Lamp",
        "category": "Home",
        "price": 68.00,
        "compare_price": 85.00,
        "stock": 16,
        "rating": 4.7,
        "review_count": 96,
        "badge": None,
        "description": (
            "Minimalist brushed-metal LED desk lamp with stepless dimming, adjustable warm-to-daylight "
            "color temperature, and eye-care glare-free diffusion."
        ),
        "specs": ["2700K–6500K", "Touch Dimmer", "CRI 95+", "Aluminum Frame"],
        "image": "/static/images/lamp.svg",
    },
    {
        "slug": "nomad-commuter-pack",
        "name": "Nomad Commuter Pack",
        "category": "Accessories",
        "price": 95.00,
        "compare_price": 120.00,
        "stock": 25,
        "rating": 4.9,
        "review_count": 221,
        "badge": "Best Seller",
        "description": (
            "Weather-resistant 22L everyday backpack with a suspended 16-inch laptop sleeve, "
            "hidden passport pocket, and breathable contoured shoulder straps."
        ),
        "specs": ["22L Capacity", "16\" Laptop Sleeve", "Water Resistant", "Recycled Fabric"],
        "image": "/static/images/backpack.svg",
    },
    {
        "slug": "brew-ceramic-tumbler",
        "name": "Brew Insulated Tumbler",
        "category": "Home",
        "price": 32.00,
        "compare_price": None,
        "stock": 50,
        "rating": 4.5,
        "review_count": 128,
        "badge": None,
        "description": (
            "Double-wall stainless tumbler lined with true ceramic coating so coffee and tea "
            "stay hot for 6 hours without metallic aftertaste."
        ),
        "specs": ["350ml Capacity", "Ceramic Liner", "Leakproof Lid", "BPA Free"],
        "image": "/static/images/tumbler.svg",
    },
    {
        "slug": "bolt-power-bank",
        "name": "Bolt Mag Power Bank",
        "category": "Accessories",
        "price": 49.00,
        "compare_price": 62.00,
        "stock": 35,
        "rating": 4.6,
        "review_count": 154,
        "badge": "Sale",
        "description": (
            "Slim 10,000mAh magnetic power bank delivering 20W USB-C PD wired charging "
            "and snap-on wireless top-ups with a subtle LED level strip."
        ),
        "specs": ["10,000mAh", "20W USB-C PD", "Magnetic Snap", "Airline Safe"],
        "image": "/static/images/powerbank.svg",
    },
    {
        "slug": "echo-mini-speaker",
        "name": "Halo Portable Speaker",
        "category": "Audio",
        "price": 74.00,
        "compare_price": 95.00,
        "stock": 20,
        "rating": 4.7,
        "review_count": 112,
        "badge": None,
        "description": (
            "360-degree woven-fabric Bluetooth speaker with rich room-filling sound, "
            "stereo pairing support, and dustproof outdoor durability."
        ),
        "specs": ["360° Sound", "16h Playtime", "IP67 Rated", "Stereo Pairing"],
        "image": "/static/images/speaker.svg",
    },
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exc: BaseException | None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            compare_price REAL,
            stock INTEGER NOT NULL DEFAULT 0,
            rating REAL NOT NULL DEFAULT 4.5,
            review_count INTEGER NOT NULL DEFAULT 0,
            badge TEXT,
            description TEXT NOT NULL,
            specs_json TEXT NOT NULL,
            image TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            postal_code TEXT NOT NULL,
            country TEXT NOT NULL,
            card_last4 TEXT NOT NULL,
            subtotal REAL NOT NULL,
            shipping REAL NOT NULL,
            tax REAL NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            unit_price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            image TEXT NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
        """
    )

    now = utc_now_iso()
    count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        for p in SEED_PRODUCTS:
            conn.execute(
                """
                INSERT INTO products (
                    slug, name, category, price, compare_price, stock,
                    rating, review_count, badge, description, specs_json, image, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["slug"],
                    p["name"],
                    p["category"],
                    p["price"],
                    p["compare_price"],
                    p["stock"],
                    p["rating"],
                    p["review_count"],
                    p["badge"],
                    p["description"],
                    json.dumps(p["specs"]),
                    p["image"],
                    now,
                ),
            )

    demo_exists = conn.execute(
        "SELECT 1 FROM users WHERE email = ?", ("demo@shopora.com",)
    ).fetchone()
    if demo_exists is None:
        conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (
                "Demo Shopper",
                "demo@shopora.com",
                generate_password_hash("demo1234"),
                now,
            ),
        )

    conn.commit()
    conn.close()


def serialize_product(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "name": row["name"],
        "category": row["category"],
        "price": round(float(row["price"]), 2),
        "compare_price": round(float(row["compare_price"]), 2)
        if row["compare_price"] is not None
        else None,
        "stock": int(row["stock"]),
        "rating": round(float(row["rating"]), 1),
        "review_count": int(row["review_count"]),
        "badge": row["badge"],
        "description": row["description"],
        "specs": json.loads(row["specs_json"]),
        "image": row["image"],
    }


def get_current_user() -> dict[str, Any] | None:
    user_id = session.get("user_id")
    if not user_id:
        return None
    row = get_db().execute(
        "SELECT id, name, email, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if row is None:
        session.pop("user_id", None)
        return None
    return dict(row)


def is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    return target.startswith("/") and not target.startswith("//") and "\\" not in target


def api_login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if get_current_user() is None:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        return fn(*args, **kwargs)

    return wrapper


def get_guest_cart() -> dict[str, int]:
    raw = session.get("guest_cart")
    if not isinstance(raw, dict):
        return {}
    cleaned: dict[str, int] = {}
    for k, v in raw.items():
        try:
            pid = int(k)
            qty = int(v)
        except (TypeError, ValueError):
            continue
        if pid > 0 and qty > 0:
            cleaned[str(pid)] = qty
    return cleaned


def save_guest_cart(cart: dict[str, int]) -> None:
    session["guest_cart"] = cart
    session.modified = True


def merge_guest_cart_into_user(user_id: int) -> None:
    guest_cart = get_guest_cart()
    if not guest_cart:
        return
    db = get_db()
    for pid_str, qty in guest_cart.items():
        pid = int(pid_str)
        product = db.execute("SELECT id, stock FROM products WHERE id = ?", (pid,)).fetchone()
        if product is None or product["stock"] <= 0:
            continue
        existing = db.execute(
            "SELECT quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user_id, pid),
        ).fetchone()
        new_qty = min(int(product["stock"]), (int(existing["quantity"]) if existing else 0) + qty)
        if existing:
            db.execute(
                "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND product_id = ?",
                (new_qty, user_id, pid),
            )
        else:
            db.execute(
                "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
                (user_id, pid, new_qty),
            )
    db.commit()
    session.pop("guest_cart", None)
    session.modified = True


def compute_cart_payload() -> dict[str, Any]:
    user = get_current_user()
    db = get_db()
    items: list[dict[str, Any]] = []

    if user is not None:
        rows = db.execute(
            """
            SELECT c.product_id, c.quantity, p.name, p.price, p.stock, p.image, p.category
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            WHERE c.user_id = ?
            ORDER BY c.id ASC
            """,
            (user["id"],),
        ).fetchall()
        for r in rows:
            qty = min(int(r["quantity"]), int(r["stock"])) if r["stock"] > 0 else 0
            if qty <= 0:
                continue
            price = float(r["price"])
            items.append(
                {
                    "product_id": r["product_id"],
                    "name": r["name"],
                    "category": r["category"],
                    "price": round(price, 2),
                    "stock": int(r["stock"]),
                    "image": r["image"],
                    "quantity": qty,
                    "line_total": round(price * qty, 2),
                }
            )
    else:
        guest = get_guest_cart()
        if guest:
            pids = [int(k) for k in guest.keys()]
            placeholders = ",".join("?" for _ in pids)
            rows = db.execute(
                f"SELECT id, name, price, stock, image, category FROM products WHERE id IN ({placeholders})",
                pids,
            ).fetchall()
            for r in rows:
                qty = min(guest.get(str(r["id"]), 0), int(r["stock"]))
                if qty <= 0:
                    continue
                price = float(r["price"])
                items.append(
                    {
                        "product_id": r["id"],
                        "name": r["name"],
                        "category": r["category"],
                        "price": round(price, 2),
                        "stock": int(r["stock"]),
                        "image": r["image"],
                        "quantity": qty,
                        "line_total": round(price * qty, 2),
                    }
                )

    subtotal = round(sum(item["line_total"] for item in items), 2)
    shipping = 0.0 if (subtotal == 0 or subtotal >= FREE_SHIPPING_THRESHOLD) else STANDARD_SHIPPING
    tax = round(subtotal * TAX_RATE, 2)
    total = round(subtotal + shipping + tax, 2)
    count = sum(item["quantity"] for item in items)

    return {
        "items": items,
        "item_count": count,
        "subtotal": subtotal,
        "shipping": round(shipping, 2),
        "tax": tax,
        "total": total,
        "free_shipping_threshold": FREE_SHIPPING_THRESHOLD,
        "free_shipping_remaining": round(max(0.0, FREE_SHIPPING_THRESHOLD - subtotal), 2),
    }


@app.context_processor
def inject_globals() -> dict[str, Any]:
    return {
        "current_user": get_current_user(),
        "github_repo_url": GITHUB_REPO_URL,
    }


@app.after_request
def apply_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


# -------------------- Page Routes --------------------

@app.get("/")
def home():
    return render_template("index.html")


@app.get("/login")
def login_page():
    next_url = request.args.get("next", "/")
    if not is_safe_next_url(next_url):
        next_url = "/"
    if get_current_user() is not None:
        return redirect(next_url)
    return render_template("login.html", next_url=next_url)


@app.get("/checkout")
def checkout_page():
    if get_current_user() is None:
        return redirect(url_for("login_page", next="/checkout"))
    return render_template("checkout.html")


@app.get("/orders")
def orders_page():
    if get_current_user() is None:
        return redirect(url_for("login_page", next="/orders"))
    return render_template("orders.html")


# -------------------- Auth API --------------------

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.get("/api/auth/me")
def api_me():
    user = get_current_user()
    return jsonify({"authenticated": user is not None, "user": user})


@app.post("/api/auth/register")
def api_register():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if len(name) < 2 or len(name) > 80:
        return jsonify({"error": "Please enter your full name (2–80 characters)."}), 400
    if not EMAIL_RE.match(email) or len(email) > 120:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing is not None:
        return jsonify({"error": "An account with this email already exists."}), 409

    pw_hash = generate_password_hash(password)
    cur = db.execute(
        "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (name, email, pw_hash, utc_now_iso()),
    )
    db.commit()

    user_id = cur.lastrowid
    merge_guest_cart_into_user(user_id)
    session["user_id"] = user_id

    return (
        jsonify(
            {
                "message": "Account created successfully.",
                "user": {"id": user_id, "name": name, "email": email},
            }
        ),
        201,
    )


@app.post("/api/auth/login")
def api_login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    db = get_db()
    row = db.execute(
        "SELECT id, name, email, password_hash FROM users WHERE email = ?", (email,)
    ).fetchone()
    if row is None or not check_password_hash(row["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    merge_guest_cart_into_user(row["id"])
    session["user_id"] = row["id"]

    return jsonify(
        {
            "message": "Logged in successfully.",
            "user": {"id": row["id"], "name": row["name"], "email": row["email"]},
        }
    )


@app.post("/api/auth/logout")
def api_logout():
    session.pop("user_id", None)
    return jsonify({"message": "Logged out successfully."})


# -------------------- Catalog API --------------------

@app.get("/api/categories")
def api_categories():
    rows = get_db().execute(
        """
        SELECT category, COUNT(*) AS count
        FROM products
        GROUP BY category
        ORDER BY category ASC
        """
    ).fetchall()
    return jsonify(
        {"categories": [{"name": r["category"], "count": int(r["count"])} for r in rows]}
    )


@app.get("/api/products")
def api_products():
    category = request.args.get("category", "").strip()
    query = request.args.get("q", "").strip()
    sort = request.args.get("sort", "featured").strip()

    sql = "SELECT * FROM products WHERE 1=1"
    params: list[Any] = []

    if category and category.lower() != "all":
        sql += " AND LOWER(category) = LOWER(?)"
        params.append(category)

    if query:
        pattern = f"%{query}%"
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
        params.extend([pattern, pattern, pattern])

    sort_map = {
        "featured": "id ASC",
        "price_asc": "price ASC, id ASC",
        "price_desc": "price DESC, id ASC",
        "rating_desc": "rating DESC, review_count DESC",
    }
    sql += f" ORDER BY {sort_map.get(sort, 'id ASC')}"

    rows = get_db().execute(sql, params).fetchall()
    return jsonify({"products": [serialize_product(r) for r in rows]})


@app.get("/api/products/<int:product_id>")
def api_product_detail(product_id: int):
    row = get_db().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Product not found."}), 404
    return jsonify({"product": serialize_product(row)})


# -------------------- Cart API --------------------

@app.get("/api/cart")
def api_get_cart():
    return jsonify(compute_cart_payload())


@app.post("/api/cart")
def api_add_to_cart():
    data = request.get_json(silent=True) or {}
    try:
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid product ID or quantity."}), 400

    if quantity <= 0:
        return jsonify({"error": "Quantity must be at least 1."}), 400

    db = get_db()
    product = db.execute("SELECT id, name, stock FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        return jsonify({"error": "Product not found."}), 404
    if product["stock"] <= 0:
        return jsonify({"error": f"{product['name']} is currently out of stock."}), 409

    user = get_current_user()
    if user is not None:
        existing = db.execute(
            "SELECT quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user["id"], product_id),
        ).fetchone()
        new_qty = (int(existing["quantity"]) if existing else 0) + quantity
        if new_qty > int(product["stock"]):
            return (
                jsonify({"error": f"Only {product['stock']} unit(s) of {product['name']} in stock."}),
                409,
            )
        if existing:
            db.execute(
                "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND product_id = ?",
                (new_qty, user["id"], product_id),
            )
        else:
            db.execute(
                "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
                (user["id"], product_id, new_qty),
            )
        db.commit()
    else:
        guest = get_guest_cart()
        new_qty = guest.get(str(product_id), 0) + quantity
        if new_qty > int(product["stock"]):
            return (
                jsonify({"error": f"Only {product['stock']} unit(s) of {product['name']} in stock."}),
                409,
            )
        guest[str(product_id)] = new_qty
        save_guest_cart(guest)

    return jsonify(compute_cart_payload())


@app.patch("/api/cart/<int:product_id>")
def api_update_cart_item(product_id: int):
    data = request.get_json(silent=True) or {}
    try:
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return jsonify({"error": "Quantity must be an integer."}), 400

    db = get_db()
    user = get_current_user()

    if quantity <= 0:
        if user is not None:
            db.execute(
                "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
                (user["id"], product_id),
            )
            db.commit()
        else:
            guest = get_guest_cart()
            guest.pop(str(product_id), None)
            save_guest_cart(guest)
        return jsonify(compute_cart_payload())

    product = db.execute("SELECT id, name, stock FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        return jsonify({"error": "Product not found."}), 404
    if quantity > int(product["stock"]):
        return (
            jsonify({"error": f"Only {product['stock']} unit(s) of {product['name']} available."}),
            409,
        )

    if user is not None:
        cur = db.execute(
            "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND product_id = ?",
            (quantity, user["id"], product_id),
        )
        if cur.rowcount == 0:
            db.execute(
                "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
                (user["id"], product_id, quantity),
            )
        db.commit()
    else:
        guest = get_guest_cart()
        guest[str(product_id)] = quantity
        save_guest_cart(guest)

    return jsonify(compute_cart_payload())


@app.delete("/api/cart/<int:product_id>")
def api_delete_cart_item(product_id: int):
    user = get_current_user()
    if user is not None:
        db = get_db()
        db.execute(
            "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user["id"], product_id),
        )
        db.commit()
    else:
        guest = get_guest_cart()
        guest.pop(str(product_id), None)
        save_guest_cart(guest)
    return jsonify(compute_cart_payload())


# -------------------- Orders API --------------------

def serialize_order(order_row: sqlite3.Row, item_rows: list[sqlite3.Row]) -> dict[str, Any]:
    return {
        "id": order_row["id"],
        "order_number": order_row["order_number"],
        "full_name": order_row["full_name"],
        "email": order_row["email"],
        "address": order_row["address"],
        "city": order_row["city"],
        "postal_code": order_row["postal_code"],
        "country": order_row["country"],
        "card_last4": order_row["card_last4"],
        "subtotal": round(float(order_row["subtotal"]), 2),
        "shipping": round(float(order_row["shipping"]), 2),
        "tax": round(float(order_row["tax"]), 2),
        "total": round(float(order_row["total"]), 2),
        "status": order_row["status"],
        "created_at": order_row["created_at"],
        "items": [
            {
                "product_id": i["product_id"],
                "product_name": i["product_name"],
                "unit_price": round(float(i["unit_price"]), 2),
                "quantity": int(i["quantity"]),
                "image": i["image"],
                "line_total": round(float(i["unit_price"]) * int(i["quantity"]), 2),
            }
            for i in item_rows
        ],
    }


@app.post("/api/orders")
@api_login_required
def api_create_order():
    user = get_current_user()
    assert user is not None

    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", user["email"])).strip().lower()
    address = str(data.get("address", "")).strip()
    city = str(data.get("city", "")).strip()
    postal_code = str(data.get("postal_code", "")).strip()
    country = str(data.get("country", "")).strip()
    card_digits = re.sub(r"\D", "", str(data.get("card_number", "")))

    if not all([full_name, address, city, postal_code, country]):
        return jsonify({"error": "Please fill out all shipping address fields."}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Please enter a valid contact email."}), 400
    if len(card_digits) < 4:
        return jsonify({"error": "Please enter a valid demo card number (at least 4 digits)."}), 400
    card_last4 = card_digits[-4:]

    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        cart_rows = db.execute(
            """
            SELECT c.product_id, c.quantity, p.name, p.price, p.stock, p.image
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            WHERE c.user_id = ?
            """,
            (user["id"],),
        ).fetchall()

        if not cart_rows:
            db.rollback()
            return jsonify({"error": "Your cart is empty."}), 400

        for r in cart_rows:
            if int(r["quantity"]) > int(r["stock"]):
                db.rollback()
                return (
                    jsonify({"error": f"Insufficient stock for {r['name']} ({r['stock']} left)."}),
                    409,
                )

        subtotal = round(sum(float(r["price"]) * int(r["quantity"]) for r in cart_rows), 2)
        shipping = 0.0 if subtotal >= FREE_SHIPPING_THRESHOLD else STANDARD_SHIPPING
        tax = round(subtotal * TAX_RATE, 2)
        total = round(subtotal + shipping + tax, 2)

        order_number = f"SHP-{datetime.now(timezone.utc).strftime('%y%m%d')}-{secrets.token_hex(3).upper()}"
        now = utc_now_iso()

        cur = db.execute(
            """
            INSERT INTO orders (
                order_number, user_id, full_name, email, address, city, postal_code, country,
                card_last4, subtotal, shipping, tax, total, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_number,
                user["id"],
                full_name,
                email,
                address,
                city,
                postal_code,
                country,
                card_last4,
                subtotal,
                round(shipping, 2),
                tax,
                total,
                "Confirmed",
                now,
            ),
        )
        order_id = cur.lastrowid

        for r in cart_rows:
            db.execute(
                """
                INSERT INTO order_items (
                    order_id, product_id, product_name, unit_price, quantity, image
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (order_id, r["product_id"], r["name"], float(r["price"]), int(r["quantity"]), r["image"]),
            )
            db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (int(r["quantity"]), r["product_id"]),
            )

        db.execute("DELETE FROM cart_items WHERE user_id = ?", (user["id"],))
        db.commit()

        order_row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        item_rows = db.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC", (order_id,)
        ).fetchall()
        return jsonify({"order": serialize_order(order_row, item_rows)}), 201
    except sqlite3.Error:
        db.rollback()
        return jsonify({"error": "Failed to place order. Please try again."}), 500


@app.get("/api/orders")
@api_login_required
def api_list_orders():
    user = get_current_user()
    assert user is not None
    db = get_db()
    order_rows = db.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user["id"],)
    ).fetchall()
    orders = []
    for o in order_rows:
        items = db.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC", (o["id"],)
        ).fetchall()
        orders.append(serialize_order(o, items))
    return jsonify({"orders": orders})


@app.get("/api/orders/<int:order_id>")
@api_login_required
def api_order_detail(order_id: int):
    user = get_current_user()
    assert user is not None
    db = get_db()
    o = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?", (order_id, user["id"])
    ).fetchone()
    if o is None:
        return jsonify({"error": "Order not found."}), 404
    items = db.execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC", (o["id"],)
    ).fetchall()
    return jsonify({"order": serialize_order(o, items)})


init_db()

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
