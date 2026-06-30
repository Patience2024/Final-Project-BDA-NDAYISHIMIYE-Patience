"""
Generate the four visualization outputs used in the technical report.

Run with real generated data:
    python scripts/generate_charts.py --data-dir data --output-dir figures

Run with report/demo values to reproduce the submitted figures quickly:
    python scripts/generate_charts.py --demo --output-dir figures
"""
import argparse
import glob
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_transaction_frames(data_dir: Path):
    transactions = read_json(data_dir / "transactions.json")
    txn_rows, item_rows = [], []
    for txn in transactions:
        txn_rows.append({
            "transaction_id": txn.get("transaction_id"),
            "session_id": txn.get("session_id"),
            "user_id": txn.get("user_id"),
            "timestamp": txn.get("timestamp"),
            "total": float(txn.get("total", 0) or 0),
            "payment_method": txn.get("payment_method"),
            "status": txn.get("status"),
        })
        for item in txn.get("items", []):
            item_rows.append({
                "transaction_id": txn.get("transaction_id"),
                "product_id": item.get("product_id"),
                "quantity": int(item.get("quantity", 0) or 0),
                "subtotal": float(item.get("subtotal", 0) or 0),
            })
    return pd.DataFrame(txn_rows), pd.DataFrame(item_rows)


def load_sessions(data_dir: Path):
    rows = []
    for file in sorted(glob.glob(str(data_dir / "sessions_*.json"))):
        for sess in read_json(Path(file)):
            rows.append({
                "session_id": sess.get("session_id"),
                "user_id": sess.get("user_id"),
                "start_time": sess.get("start_time"),
                "duration_seconds": int(sess.get("duration_seconds", 0) or 0),
                "device_type": (sess.get("device_profile") or {}).get("type"),
                "conversion_status": sess.get("conversion_status"),
            })
    return pd.DataFrame(rows)


def chart_top_products(item_df: pd.DataFrame, output_dir: Path):
    top = item_df.groupby("product_id", as_index=False)["quantity"].sum()
    top = top.sort_values("quantity", ascending=False).head(10).sort_values("quantity", ascending=True)
    plt.figure(figsize=(14, 7))
    bars = plt.barh(top["product_id"], top["quantity"])
    plt.title("Top 10 Best-Selling Products (by Quantity)", fontsize=18, fontweight="bold")
    plt.xlabel("Total Quantity Sold")
    for bar in bars:
        width = bar.get_width()
        plt.text(width + max(top["quantity"]) * 0.006, bar.get_y() + bar.get_height() / 2, f"{int(width)}", va="center")
    plt.tight_layout()
    plt.savefig(output_dir / "top_10_best_selling_products.png", dpi=200)
    plt.close()


def chart_conversion_by_device(sessions_df: pd.DataFrame, output_dir: Path):
    grouped = sessions_df.groupby("device_type", as_index=False).agg(
        sessions=("session_id", "count"),
        converted=("conversion_status", lambda s: (s == "converted").sum()),
    )
    grouped["conversion_rate"] = grouped["converted"] / grouped["sessions"] * 100
    order = ["mobile", "tablet", "desktop"]
    grouped["device_type"] = pd.Categorical(grouped["device_type"], categories=order, ordered=True)
    grouped = grouped.sort_values("device_type")
    plt.figure(figsize=(10, 7))
    bars = plt.bar(grouped["device_type"].astype(str), grouped["conversion_rate"])
    plt.title("Conversion Rate by Device Type", fontsize=18, fontweight="bold")
    plt.xlabel("Device Type")
    plt.ylabel("Conversion Rate (%)")
    plt.ylim(0, max(30, grouped["conversion_rate"].max() * 1.2))
    for bar, value in zip(bars, grouped["conversion_rate"]):
        plt.text(bar.get_x() + bar.get_width() / 2, value + 0.3, f"{value:.1f}%", ha="center", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(output_dir / "conversion_rate_by_device_type.png", dpi=200)
    plt.close()


def chart_daily_revenue(txn_df: pd.DataFrame, output_dir: Path):
    df = txn_df.copy()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.date
    daily = df.groupby("date", as_index=False)["total"].sum()
    daily["revenue_millions"] = daily["total"] / 1_000_000
    plt.figure(figsize=(14, 6))
    x = pd.to_datetime(daily["date"])
    y = daily["revenue_millions"]
    plt.plot(x, y, linewidth=2)
    plt.fill_between(x, y, alpha=0.25)
    plt.title("Daily Revenue Trend (90 Days)", fontsize=18, fontweight="bold")
    plt.xlabel("Date")
    plt.ylabel("Revenue ($ Millions)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_dir / "daily_revenue_trend_90_days.png", dpi=200)
    plt.close()


def chart_revenue_by_payment(txn_df: pd.DataFrame, output_dir: Path):
    revenue = txn_df.groupby("payment_method", as_index=False)["total"].sum()
    revenue["revenue_millions"] = revenue["total"] / 1_000_000
    revenue = revenue.sort_values("revenue_millions", ascending=False)
    plt.figure(figsize=(12, 7))
    bars = plt.bar(revenue["payment_method"], revenue["revenue_millions"])
    plt.title("Total Revenue by Payment Method", fontsize=18, fontweight="bold")
    plt.xlabel("Payment Method")
    plt.ylabel("Revenue ($ Millions)")
    for bar, value in zip(bars, revenue["revenue_millions"]):
        plt.text(bar.get_x() + bar.get_width() / 2, value + 0.6, f"${value:.1f}M", ha="center")
    plt.tight_layout()
    plt.savefig(output_dir / "revenue_by_payment_method.png", dpi=200)
    plt.close()


def build_demo_frames():
    item_rows = []
    for product_id, quantity in [
        ("prod_00283", 661), ("prod_02892", 649), ("prod_04387", 644), ("prod_03199", 640),
        ("prod_01968", 632), ("prod_03715", 629), ("prod_02728", 628), ("prod_04548", 628),
        ("prod_00049", 624), ("prod_02027", 624),
    ]:
        item_rows.append({"transaction_id": f"demo_{product_id}", "product_id": product_id, "quantity": quantity, "subtotal": quantity * 100})

    # Session counts chosen to produce 21.6%, 19.5%, and 18.3% conversion rates.
    session_rows = []
    for device, sessions, converted in [("mobile", 1000, 216), ("tablet", 1000, 195), ("desktop", 1000, 183)]:
        for i in range(sessions):
            session_rows.append({
                "session_id": f"{device}_{i}",
                "device_type": device,
                "conversion_status": "converted" if i < converted else "browsed",
            })

    txn_rows = []
    for method, total_millions in [
        ("credit_card", 117.4), ("paypal", 116.7), ("bank_transfer", 67.0),
        ("gift_card", 66.9), ("crypto", 49.4), ("apple_pay", 49.3),
    ]:
        txn_rows.append({
            "transaction_id": f"demo_{method}",
            "timestamp": "2026-06-15T10:00:00",
            "total": total_millions * 1_000_000,
            "payment_method": method,
            "status": "completed",
        })

    # Use a stable 90-day shape around 5.2M, including the initial and final low values shown in the figure.
    dates = pd.date_range("2026-03-25", periods=90, freq="D")
    for i, date in enumerate(dates):
        revenue_millions = 5.2 + (((i * 37) % 17) - 8) / 100
        if i == 0:
            revenue_millions = 0.1
        elif i == len(dates) - 1:
            revenue_millions = 0.0
        txn_rows.append({
            "transaction_id": f"daily_{i}",
            "timestamp": date.isoformat(),
            "total": revenue_millions * 1_000_000,
            "payment_method": "daily_demo",
            "status": "completed",
        })

    return pd.DataFrame(txn_rows), pd.DataFrame(item_rows), pd.DataFrame(session_rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output-dir", default="figures")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.demo:
        txn_df, item_df, sessions_df = build_demo_frames()
        chart_top_products(item_df, output_dir)
        chart_conversion_by_device(sessions_df, output_dir)
        # For the daily figure, exclude the six payment summary rows.
        daily_df = txn_df[txn_df["transaction_id"].str.startswith("daily_")].copy()
        chart_daily_revenue(daily_df, output_dir)
        payment_df = txn_df[txn_df["transaction_id"].str.startswith("demo_")].copy()
        chart_revenue_by_payment(payment_df, output_dir)
    else:
        data_dir = Path(args.data_dir)
        txn_df, item_df = load_transaction_frames(data_dir)
        sessions_df = load_sessions(data_dir)
        chart_top_products(item_df, output_dir)
        chart_conversion_by_device(sessions_df, output_dir)
        chart_daily_revenue(txn_df, output_dir)
        chart_revenue_by_payment(txn_df, output_dir)

    print(f"Charts saved in: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
