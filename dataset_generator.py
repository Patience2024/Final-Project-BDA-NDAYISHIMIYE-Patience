"""
Dataset generator for the AUCA Big Data Analytics final project.

The original assignment proposes a very large e-commerce dataset. This script keeps the
same data structure but allows the size to be controlled from the command line so that the
project can be reproduced on a normal laptop.

Outputs:
- users.json
- products.json
- categories.json
- transactions.json
- sessions_0.json, sessions_1.json, ...
"""
import argparse
import datetime as dt
import json
import random
import uuid
from pathlib import Path

import numpy as np
from faker import Faker

fake = Faker()


def sid(prefix: str, length: int = 10) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:length]}"


def dump_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def build_categories(n_categories: int):
    categories = []
    for cat_id in range(n_categories):
        subcats = []
        for sub_id in range(random.randint(3, 5)):
            subcats.append({
                "subcategory_id": f"sub_{cat_id:03d}_{sub_id:02d}",
                "name": fake.bs().title(),
                "profit_margin": round(random.uniform(0.10, 0.40), 2),
            })
        categories.append({
            "category_id": f"cat_{cat_id:03d}",
            "name": fake.company(),
            "subcategories": subcats,
        })
    return categories


def build_products(n_products: int, categories, timespan_days: int):
    products = []
    start = dt.datetime.now() - dt.timedelta(days=timespan_days * 2)
    for prod_id in range(n_products):
        category = random.choice(categories)
        subcategory = random.choice(category["subcategories"])
        base_price = round(random.uniform(5, 500), 2)
        price_history = []
        first_date = fake.date_time_between(start_date=start, end_date="now")
        price_history.append({"price": base_price, "date": first_date.isoformat()})
        for _ in range(random.randint(0, 2)):
            change_date = fake.date_time_between(start_date=first_date, end_date="now")
            price_history.append({
                "price": round(base_price * random.uniform(0.8, 1.2), 2),
                "date": change_date.isoformat(),
            })
        price_history.sort(key=lambda x: x["date"])
        products.append({
            "product_id": f"prod_{prod_id:05d}",
            "name": fake.catch_phrase().title(),
            "category_id": category["category_id"],
            "subcategory_id": subcategory["subcategory_id"],
            "base_price": price_history[-1]["price"],
            "current_stock": random.randint(20, 1500),
            "is_active": random.choices([True, False], weights=[0.95, 0.05])[0],
            "price_history": price_history,
            "creation_date": price_history[0]["date"],
        })
    return products


def build_users(n_users: int, timespan_days: int):
    users = []
    for user_id in range(n_users):
        reg_date = fake.date_time_between(start_date=f"-{timespan_days * 3}d", end_date=f"-{timespan_days}d")
        users.append({
            "user_id": f"user_{user_id:06d}",
            "geo_data": {
                "city": fake.city(),
                "state": fake.state_abbr(),
                "country": fake.country_code(),
            },
            "registration_date": reg_date.isoformat(),
            "last_active": fake.date_time_between(start_date=reg_date, end_date="now").isoformat(),
        })
    return users


def next_page(previous: str | None) -> str:
    if previous is None:
        return random.choice(["home", "search", "category_listing"])
    transitions = {
        "home": (["category_listing", "search", "product_detail"], [0.5, 0.3, 0.2]),
        "category_listing": (["product_detail", "search", "home"], [0.7, 0.2, 0.1]),
        "search": (["product_detail", "category_listing", "home"], [0.65, 0.25, 0.10]),
        "product_detail": (["product_detail", "cart", "category_listing"], [0.35, 0.35, 0.30]),
        "cart": (["checkout", "product_detail", "home"], [0.65, 0.25, 0.10]),
        "checkout": (["confirmation", "cart"], [0.80, 0.20]),
        "confirmation": (["home", "product_detail"], [0.70, 0.30]),
    }
    choices, weights = transitions.get(previous, (["home"], [1]))
    return random.choices(choices, weights=weights)[0]


def generate_sessions_transactions(users, products, categories, n_sessions: int, target_transactions: int, timespan_days: int):
    product_index = {p["product_id"]: p for p in products}
    sessions = []
    transactions = []
    start_window = f"-{timespan_days}d"

    for _ in range(n_sessions):
        user = random.choice(users)
        session_id = sid("sess")
        start_time = fake.date_time_between(start_date=start_window, end_date="now")
        duration = random.randint(30, 3600)
        page_views = []
        viewed_products = []
        cart = {}
        previous_page = None
        n_pages = random.randint(3, 15)
        offsets = sorted(random.sample(range(0, max(duration, n_pages + 1)), n_pages))

        for i, offset in enumerate(offsets):
            page = next_page(previous_page)
            previous_page = page
            product = None
            category = None
            if page == "product_detail":
                product = random.choice(products)
                category = next(c for c in categories if c["category_id"] == product["category_id"])
                viewed_products.append(product["product_id"])
                if product["is_active"] and random.random() < 0.30:
                    qty = random.randint(1, 3)
                    cart[product["product_id"]] = {
                        "quantity": cart.get(product["product_id"], {}).get("quantity", 0) + qty,
                        "price": product["base_price"],
                    }
            elif page == "category_listing":
                category = random.choice(categories)

            page_views.append({
                "timestamp": (start_time + dt.timedelta(seconds=offset)).isoformat(),
                "page_type": page,
                "product_id": product["product_id"] if product else None,
                "category_id": category["category_id"] if category else None,
                "view_duration": random.randint(10, 240),
            })

        reached_checkout = any(p["page_type"] in ["checkout", "confirmation"] for p in page_views)
        converted = bool(cart) and reached_checkout and random.random() < 0.70
        conversion_status = "converted" if converted else "abandoned" if cart else "browsed"
        sessions.append({
            "session_id": session_id,
            "user_id": user["user_id"],
            "start_time": start_time.isoformat(),
            "end_time": (start_time + dt.timedelta(seconds=duration)).isoformat(),
            "duration_seconds": duration,
            "geo_data": {**user["geo_data"], "ip_address": fake.ipv4()},
            "device_profile": {
                "type": random.choice(["mobile", "tablet", "desktop"]),
                "os": random.choice(["iOS", "Android", "Windows", "macOS"]),
                "browser": random.choice(["Chrome", "Safari", "Firefox", "Edge"]),
            },
            "viewed_products": list(dict.fromkeys(viewed_products)),
            "page_views": page_views,
            "cart_contents": cart,
            "conversion_status": conversion_status,
            "referrer": random.choice(["direct", "email", "social", "search_engine", "affiliate"]),
        })

        if converted and len(transactions) < target_transactions:
            items = []
            for product_id, details in cart.items():
                product = product_index[product_id]
                qty = details["quantity"]
                if product["current_stock"] >= qty:
                    product["current_stock"] -= qty
                    items.append({
                        "product_id": product_id,
                        "quantity": qty,
                        "unit_price": details["price"],
                        "subtotal": round(qty * details["price"], 2),
                    })
            if items:
                subtotal = round(sum(i["subtotal"] for i in items), 2)
                discount = round(subtotal * random.choice([0, 0.05, 0.10, 0.15]), 2) if random.random() < 0.2 else 0
                transactions.append({
                    "transaction_id": sid("txn", 12),
                    "session_id": session_id,
                    "user_id": user["user_id"],
                    "timestamp": (start_time + dt.timedelta(seconds=duration)).isoformat(),
                    "items": items,
                    "subtotal": subtotal,
                    "discount": discount,
                    "total": round(subtotal - discount, 2),
                    "payment_method": random.choice(["credit_card", "paypal", "bank_transfer", "gift_card", "crypto", "apple_pay"]),
                    "status": "completed",
                })

    # Add direct/background transactions if checkout conversions did not reach the target.
    while len(transactions) < target_transactions:
        user = random.choice(users)
        items = []
        for product in random.sample(products, k=min(3, len(products))):
            if product["is_active"] and product["current_stock"] > 0:
                qty = random.randint(1, min(3, product["current_stock"]))
                product["current_stock"] -= qty
                items.append({
                    "product_id": product["product_id"],
                    "quantity": qty,
                    "unit_price": product["base_price"],
                    "subtotal": round(qty * product["base_price"], 2),
                })
        if items:
            subtotal = round(sum(i["subtotal"] for i in items), 2)
            transactions.append({
                "transaction_id": sid("txn", 12),
                "session_id": None,
                "user_id": user["user_id"],
                "timestamp": fake.date_time_between(start_date=start_window, end_date="now").isoformat(),
                "items": items,
                "subtotal": subtotal,
                "discount": 0,
                "total": subtotal,
                "payment_method": random.choice(["credit_card", "paypal", "bank_transfer", "gift_card", "crypto", "apple_pay"]),
                "status": random.choice(["completed", "processing", "shipped", "delivered"]),
            })
    return sessions, transactions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="data", help="Output folder for JSON files")
    parser.add_argument("--users", type=int, default=1000)
    parser.add_argument("--products", type=int, default=500)
    parser.add_argument("--categories", type=int, default=25)
    parser.add_argument("--sessions", type=int, default=10000)
    parser.add_argument("--transactions", type=int, default=2500)
    parser.add_argument("--timespan-days", type=int, default=90)
    parser.add_argument("--chunk-size", type=int, default=50000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--full", action="store_true", help="Use assignment-scale values: 10000 users, 5000 products, 2M sessions, 500k transactions")
    args = parser.parse_args()

    if args.full:
        args.users, args.products, args.categories, args.sessions, args.transactions = 10000, 5000, 25, 2_000_000, 500_000

    np.random.seed(args.seed)
    random.seed(args.seed)
    Faker.seed(args.seed)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    categories = build_categories(args.categories)
    products = build_products(args.products, categories, args.timespan_days)
    users = build_users(args.users, args.timespan_days)
    sessions, transactions = generate_sessions_transactions(users, products, categories, args.sessions, args.transactions, args.timespan_days)

    dump_json(out_dir / "users.json", users)
    dump_json(out_dir / "products.json", products)
    dump_json(out_dir / "categories.json", categories)
    dump_json(out_dir / "transactions.json", transactions)
    for i in range(0, len(sessions), args.chunk_size):
        dump_json(out_dir / f"sessions_{i // args.chunk_size}.json", sessions[i:i + args.chunk_size])

    print("Dataset generation complete")
    print(f"users={len(users):,}, products={len(products):,}, categories={len(categories):,}")
    print(f"sessions={len(sessions):,}, transactions={len(transactions):,}")
    print(f"Output folder: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
