"""
Load a representative subset of sessions into HBase using happybase.

Prerequisites:
- HBase Thrift server running, usually on localhost:9090
- Table created using scripts/hbase_schema.hbase

Run:
    python scripts/hbase_loader.py --data-dir data --limit 10000
"""
import argparse
import glob
import json
from pathlib import Path

import happybase

MAX_TS = 9_999_999_999


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def reverse_timestamp(iso_timestamp: str) -> str:
    # Compact, deterministic order key. In real production this would use epoch milliseconds.
    digits = "".join(ch for ch in iso_timestamp if ch.isdigit())[:10]
    value = int(digits) if digits else 0
    return str(MAX_TS - (value % MAX_TS)).zfill(10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=9090)
    parser.add_argument("--limit", type=int, default=10000)
    args = parser.parse_args()

    connection = happybase.Connection(host=args.host, port=args.port)
    table = connection.table("user_sessions")
    loaded = 0

    for file in sorted(glob.glob(str(Path(args.data_dir) / "sessions_*.json"))):
        for session in load_json(Path(file)):
            if loaded >= args.limit:
                break
            row_key = f"{session['user_id']}#{reverse_timestamp(session['start_time'])}#{session['session_id']}"
            table.put(row_key.encode(), {
                b"profile:user_id": session.get("user_id", "").encode(),
                b"profile:session_id": session.get("session_id", "").encode(),
                b"device:type": (session.get("device_profile") or {}).get("type", "").encode(),
                b"device:browser": (session.get("device_profile") or {}).get("browser", "").encode(),
                b"metrics:duration_seconds": str(session.get("duration_seconds", 0)).encode(),
                b"metrics:conversion_status": session.get("conversion_status", "").encode(),
                b"metrics:start_time": session.get("start_time", "").encode(),
                b"pages:view_count": str(len(session.get("page_views", []))).encode(),
                b"cart:item_count": str(len(session.get("cart_contents", {}))).encode(),
            })
            loaded += 1
        if loaded >= args.limit:
            break

    print(f"Loaded {loaded:,} sessions into HBase table user_sessions")
    connection.close()


if __name__ == "__main__":
    main()
