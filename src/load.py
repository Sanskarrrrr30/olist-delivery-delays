"""Load the nine CSV files into PostgreSQL, build the reporting tables, then check them."""
from db import RAW, connect, run_file

# Parents come before the tables that refer to them.
FILES = [
    ("customers", "olist_customers_dataset.csv"),
    ("sellers", "olist_sellers_dataset.csv"),
    ("products", "olist_products_dataset.csv"),
    ("category_translation", "product_category_name_translation.csv"),
    ("orders", "olist_orders_dataset.csv"),
    ("order_items", "olist_order_items_dataset.csv"),
    ("order_payments", "olist_order_payments_dataset.csv"),
    ("order_reviews", "olist_order_reviews_dataset.csv"),
    ("geolocation", "olist_geolocation_dataset.csv"),
]


def load(folder=RAW):
    with connect() as conn:
        run_file(conn, "sql/01_schema.sql")
        for table, name in FILES:
            sql = f"COPY raw.{table} FROM STDIN WITH (FORMAT csv, HEADER true)"
            # utf-8-sig drops the hidden mark at the start of the translation file
            with open(folder / name, encoding="utf-8-sig", newline="") as source:
                with conn.cursor().copy(sql) as copy:
                    while chunk := source.read(1 << 20):
                        copy.write(chunk)
            rows = conn.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
            print(f"{table:22}{rows:>10,}")
        run_file(conn, "sql/02_model.sql")
        conn.execute("ANALYZE")


def check():
    """Run every check in sql/03_checks.sql. Each returns the number of bad rows."""
    with connect() as conn:
        run_file(conn, "sql/03_checks.sql")
        results = conn.execute("SELECT * FROM mart.checks ORDER BY check_name").fetchall()
    failed = [name for name, bad in results if bad]
    for name, bad in results:
        print("FAIL" if bad else "ok  ", name, bad or "")
    if failed:
        raise SystemExit(f"{len(failed)} check(s) failed")


if __name__ == "__main__":
    load()
    check()
