"""Write the tables the Power BI report loads: one row per delivered order, plus lookups."""
import json

from db import ROOT, connect

FOLDER = ROOT / "data" / "powerbi"
NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão",
    "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "PA": "Pará",
    "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte", "RO": "Rondônia", "RR": "Roraima", "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo", "TO": "Tocantins",
}
ORDERS = """
    SELECT order_id,
           purchased_at::date                 AS order_date,
           customer_state                     AS state_code,
           left(seller_id, 8)                 AS seller,
           is_late::int                       AS late,
           coalesce(seller_shipped_late, false)::int AS seller_shipped_late,
           days_after_promise,
           promised_days,
           CASE WHEN usable THEN round((extract(epoch FROM handed_to_carrier_at - purchased_at) / 86400)::numeric, 3) END AS seller_days,
           CASE WHEN usable THEN round((extract(epoch FROM delivered_at - handed_to_carrier_at) / 86400)::numeric, 3) END AS carrier_days,
           goods_value,
           review_score
    FROM (SELECT *, handed_to_carrier_at BETWEEN purchased_at AND delivered_at AS usable
          FROM mart.delivered_orders) d
    WHERE purchased_at >= '2017-01-01'
    ORDER BY purchased_at, order_id"""


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with connect() as conn, open(FOLDER / "orders.csv", "wb") as out:
        with conn.cursor().copy(f"COPY ({ORDERS}) TO STDOUT WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')") as copy:
            for block in copy:
                out.write(block)
    lines = ["state_code,state"] + [f"{code},{name}" for code, name in NAMES.items()]
    (FOLDER / "states.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    results = json.loads((ROOT / "docs/model_results.json").read_text(encoding="utf-8"))["report"]
    lines = ["place,method,late_among_checked,late_caught", f"1,No model: any order,{results['late_pct']},10"]
    for place, (key, label) in enumerate([
            ("rule: fewest days left", "Fewest days left"),
            ("rule: fewest spare days", "Fewest spare days"),
            ("logistic regression", "Logistic regression")], start=2):
        score = results["models"][key]
        lines.append(f"{place},{label},{score['late_among_flagged_pct']},{score['late_orders_caught_pct']}")
    (FOLDER / "model.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for file in sorted(FOLDER.glob("*.csv")):
        print(file.name, f"{sum(1 for _ in open(file, encoding='utf-8')) - 1:,} rows")


if __name__ == "__main__":
    main()
