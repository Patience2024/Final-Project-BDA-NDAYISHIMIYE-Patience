"""
Load generated JSON files into MongoDB.

Run:
    python scripts/mongodb_loader.py --data-dir data --db ecommerce_analytics
"""
import argparse
import glob
import json
from pathlib import Path

from pymongo import MongoClient


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def replace_collection(db, name: str, docs):
    db[name].drop()
    if docs:
        db[name].insert_many(docs)
    print(f"Loaded {len(docs):,} records into {name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--db", default="ecommerce_analytics")
    parser.add_argument("--uri", default="mongodb://localhost:27017")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    client = MongoClient(args.uri)
    db = client[args.db]

    replace_collection(db, "users", load_json(data_dir / "users.json"))
    replace_collection(db, "products", load_json(data_dir / "products.json"))
    replace_collection(db, "categories", load_json(data_dir / "categories.json"))
    replace_collection(db, "transactions", load_json(data_dir / "transactions.json"))

    sessions = []
    for file in sorted(glob.glob(str(data_dir / "sessions_*.json"))):
        sessions.extend(load_json(Path(file)))
    replace_collection(db, "sessions", sessions)

    db.transactions.create_index("user_id")
    db.transactions.create_index("timestamp")
    db.sessions.create_index("user_id")
    db.sessions.create_index("start_time")
    db.products.create_index("category_id")
    print("MongoDB loading completed.")


if __name__ == "__main__":
    main()
