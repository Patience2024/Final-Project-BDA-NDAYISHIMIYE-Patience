"""
Integrated analytics using pandas to demonstrate the cross-system logic described in the report.

This mirrors the integrated CLV workflow that would combine:
- user profiles (MongoDB)
- transaction history (MongoDB)
- session engagement metrics (HBase/Spark)

Run:
    python scripts/integration_analytics.py --data-dir data --output outputs/customer_lifetime_value.csv
"""
import argparse
import glob
import json
from pathlib import Path

import pandas as pd


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output", default="outputs/customer_lifetime_value.csv")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    users = pd.DataFrame(load_json(data_dir / "users.json"))
    users["country"] = users["geo_data"].apply(lambda x: x.get("country") if isinstance(x, dict) else None)

    txns = pd.DataFrame(load_json(data_dir / "transactions.json"))
    txn_agg = txns.groupby("user_id", as_index=False).agg(
        purchase_count=("transaction_id", "count"),
        lifetime_value=("total", "sum"),
    )

    session_rows = []
    for file in sorted(glob.glob(str(data_dir / "sessions_*.json"))):
        for s in load_json(Path(file)):
            session_rows.append({
                "user_id": s.get("user_id"),
                "session_id": s.get("session_id"),
                "duration_seconds": s.get("duration_seconds", 0),
                "conversion_status": s.get("conversion_status"),
            })
    sessions = pd.DataFrame(session_rows)
    session_agg = sessions.groupby("user_id", as_index=False).agg(
        session_count=("session_id", "count"),
        avg_session_duration=("duration_seconds", "mean"),
        converted_sessions=("conversion_status", lambda s: (s == "converted").sum()),
    )

    clv = users[["user_id", "country"]].merge(txn_agg, on="user_id", how="left").merge(session_agg, on="user_id", how="left")
    clv = clv.fillna(0)
    clv["engagement_score"] = clv["session_count"] * 0.6 + clv["converted_sessions"] * 2.0
    clv["customer_segment"] = pd.cut(
        clv["lifetime_value"],
        bins=[-1, 0, 1000, 5000, float("inf")],
        labels=["No purchase", "Low value", "Medium value", "High value"],
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    clv.sort_values("lifetime_value", ascending=False).to_csv(output, index=False)
    print(f"Integrated CLV output saved to {output.resolve()}")


if __name__ == "__main__":
    main()
