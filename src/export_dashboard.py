"""Write docs/data.json, the only file the dashboard reads."""
import json
from decimal import Decimal

from db import ROOT, connect, run_file


def table(conn, sql):
    cursor = conn.execute(sql)
    names = [c.name for c in cursor.description]
    return [dict(zip(names, row)) for row in cursor]


def main():
    with connect() as conn:
        run_file(conn, "sql/04_dashboard.sql")
        sellers = table(conn, (ROOT / "sql/analysis/q5_sellers.sql").read_text(encoding="utf-8"))
        data = {
            "months": table(conn, "SELECT * FROM mart.dashboard ORDER BY month, state"),
            "reviews": table(conn, "SELECT * FROM mart.dashboard_reviews ORDER BY state, bucket"),
            "sellers": sellers[:10],
            "seller_count": len(sellers),
            "top50_share": sellers[49]["running_share_of_late_shipping"],
            "model": json.loads((ROOT / "docs/model_results.json").read_text(encoding="utf-8")),
        }
    text = json.dumps(data, default=lambda v: float(v) if isinstance(v, Decimal) else str(v),
                      separators=(",", ":"))
    (ROOT / "docs/data.json").write_text(text, encoding="utf-8")
    print("docs/data.json", len(text) // 1024, "KB")


if __name__ == "__main__":
    main()
