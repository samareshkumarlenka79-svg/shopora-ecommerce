# Shopora — Full-Stack E-Commerce Website

A modern, responsive e-commerce web application built with **Flask**, **SQLite**, and vanilla **HTML/CSS/JavaScript**, featuring user authentication, a live storefront, persistent shopping cart, checkout flow, and order history.

## Features

- **Storefront (`/`)**: Curated product grid, live search, category filters, sorting (`featured`, price, rating), and product detail modal.
- **Authentication (`/login`)**: Secure sign-up and sign-in with Werkzeug password hashing, session cookies (`HttpOnly`, `SameSite=Lax`), show/hide password toggle, and automatic guest-cart merge on login.
- **Shopping Cart**: Slide-over cart drawer with live quantity adjustments, stock checks, tax calculation (8%), and free-shipping progress bar ($100 threshold).
- **Checkout (`/checkout`)**: Authenticated shipping form, demo payment section (stores last 4 digits only), atomic stock deduction in SQLite, and instant order confirmation receipt.
- **Order History (`/orders`)**: View past orders, totals, shipping details, and item breakdowns scoped to the signed-in user.

## Demo Account

- **Email:** `demo@shopora.com`
- **Password:** `demo1234`

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Then open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Deploy Online (Render)

1. Go to [https://dashboard.render.com/blueprints](https://dashboard.render.com/blueprints) and sign in with GitHub.
2. Select **`samareshkumarlenka79-svg/shopora-ecommerce`** — Render will automatically detect `render.yaml` and configure Gunicorn, `SECRET_KEY`, and `COOKIE_SECURE`.
3. Click **Apply** to publish your live HTTPS URL (e.g. `https://shopora-ecommerce.onrender.com`).

> **Note:** On Render's free tier, the local SQLite database (`store.db`) resets when the instance restarts or redeploys, and automatically re-seeds the 10 products and demo account.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/products` | List products (`?category=`, `?q=`, `?sort=`) |
| `GET` | `/api/products/<id>` | Product detail |
| `GET` | `/api/categories` | Category list with item counts |
| `POST` | `/api/auth/register` | Create user account |
| `POST` | `/api/auth/login` | Sign in and merge guest cart |
| `POST` | `/api/auth/logout` | Sign out |
| `GET` | `/api/auth/me` | Current session user |
| `GET` | `/api/cart` | View cart with totals |
| `POST` | `/api/cart` | Add item to cart |
| `PATCH` | `/api/cart/<product_id>` | Update item quantity |
| `DELETE` | `/api/cart/<product_id>` | Remove item from cart |
| `POST` | `/api/orders` | Place order (auth required) |
| `GET` | `/api/orders` | Order history (auth required) |
| `GET` | `/api/orders/<id>` | Single order receipt (auth required) |
