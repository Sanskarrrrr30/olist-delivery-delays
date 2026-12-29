"""Turn orders into model inputs, using only facts known when the carrier takes the parcel.

Why that moment: most late orders were shipped on time and then lost days with the carrier.
At handover there is still time to warn the customer or chase the parcel.
"""
import pandas as pd

NUMBERS = [
    "days_left", "usual_carrier_days", "spare_days", "days_with_seller", "shipped_late",
    "distance_km", "weight_g", "goods_value", "freight_value", "items", "sellers", "weekday",
    "overall_late_30d", "state_late_30d", "seller_late_90d", "seller_orders_90d",
]
CATEGORIES = ["customer_state", "seller_state", "category"]
DAY = pd.Timedelta(days=1)


def read_orders(conn):
    """Delivered orders with a usable handover time (under 0.5% have a broken one)."""
    cursor = conn.execute("""
        SELECT order_id, purchased_at, handed_to_carrier_at AS handed_at, ship_by,
               promised_at, delivered_at, is_late,
               customer_state, seller_state, seller_id, category,
               distance_km, weight_g, goods_value, freight_value, items, sellers
        FROM mart.delivered_orders
        WHERE handed_to_carrier_at BETWEEN purchased_at AND delivered_at
        ORDER BY handed_to_carrier_at, order_id""")
    orders = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    numbers = ["goods_value", "freight_value", "weight_g", "items", "sellers"]
    orders[numbers] = orders[numbers].astype(float)
    return orders


def result_known_at(orders):
    """The first moment we could know whether an order is late.

    It is the delivery, or the end of the promised day if nothing has arrived by then.
    """
    promise_ends = orders["promised_at"].dt.normalize() + DAY
    return orders["delivered_at"].where(orders["delivered_at"] < promise_ends, promise_ends)


def _past_totals(orders, key, known_at, value, days):
    """Count and sum of `value` for results known in the `days` before each handover."""
    past = pd.DataFrame({"key": orders[key], "at": known_at, "total": value.astype(float)})
    past = past.sort_values("at", kind="stable")
    past["n"] = past.groupby("key").cumcount() + 1
    past["total"] = past.groupby("key")["total"].cumsum()

    def before(moments):
        ask = pd.DataFrame({"key": orders[key], "at": moments, "row": range(len(orders))})
        found = pd.merge_asof(ask.sort_values("at"), past, on="at", by="key", allow_exact_matches=False)
        found = found.sort_values("row")
        return found["n"].fillna(0).to_numpy(), found["total"].fillna(0).to_numpy()

    n_now, total_now = before(orders["handed_at"])
    n_then, total_then = before(orders["handed_at"] - days * DAY)
    return n_now - n_then, total_now - total_then


def _pulled_average(n, total, prior, strength):
    """An average that stays near `prior` until there are enough orders to trust it."""
    return (total + prior * strength) / (n + strength)


def add_features(orders):
    out = orders.copy()
    out["known_at"] = result_known_at(out)
    late = out["is_late"].astype(int)

    out["days_left"] = (out["promised_at"].dt.normalize() + DAY - out["handed_at"]) / DAY
    out["days_with_seller"] = (out["handed_at"] - out["purchased_at"]) / DAY
    out["shipped_late"] = (out["handed_at"] > out["ship_by"]).astype(int)
    out["weekday"] = out["handed_at"].dt.day_of_week

    carrier_days = ((out["delivered_at"] - out["handed_at"]) / DAY).clip(upper=60)
    n, total = _past_totals(out, "customer_state", out["delivered_at"], carrier_days, 60)
    out["usual_carrier_days"] = _pulled_average(n, total, prior=9, strength=10)
    out["spare_days"] = out["days_left"] - out["usual_carrier_days"]

    out["everyone"] = "all"
    n, total = _past_totals(out, "everyone", out["known_at"], late, 30)
    out["overall_late_30d"] = _pulled_average(n, total, prior=0.05, strength=50)
    n, total = _past_totals(out, "customer_state", out["known_at"], late, 30)
    out["state_late_30d"] = _pulled_average(n, total, out["overall_late_30d"], strength=30)
    n, total = _past_totals(out, "seller_id", out["known_at"], late, 90)
    out["seller_late_90d"] = _pulled_average(n, total, out["overall_late_30d"], strength=20)
    out["seller_orders_90d"] = n

    for name in CATEGORIES:
        out[name] = out[name].astype("category")
    return out.drop(columns="everyone")
