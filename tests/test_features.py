"""Checks on small made-up orders, so they run without the real data."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from features import CATEGORIES, NUMBERS, add_features, result_known_at  # noqa: E402
from train import flag_top  # noqa: E402

T = pd.Timestamp


def make_orders(n=60):
    rows = []
    for i in range(n):
        handed = T("2018-01-01 12:00") + pd.Timedelta(days=i)
        late = i % 4 == 0
        promised = handed.normalize() + pd.Timedelta(days=10)
        rows.append({
            "order_id": f"o{i:03}", "purchased_at": handed - pd.Timedelta(days=2), "handed_at": handed,
            "ship_by": handed + pd.Timedelta(days=1), "promised_at": promised,
            "delivered_at": promised + pd.Timedelta(days=3 if late else -4), "is_late": late,
            "customer_state": "SP" if i % 2 else "RJ", "seller_state": "SP", "seller_id": f"s{i % 3}",
            "category": "toys", "distance_km": 100.0, "weight_g": 500.0, "goods_value": 50.0,
            "freight_value": 10.0, "items": 1.0, "sellers": 1.0})
    return pd.DataFrame(rows)


def test_late_result_is_known_when_the_promised_day_ends():
    orders = make_orders(2)
    known = result_known_at(orders)
    assert known[0] == orders["promised_at"][0] + pd.Timedelta(days=1)   # late: when the promise ends
    assert known[1] == orders["delivered_at"][1]                         # on time: when it arrives


def test_the_future_cannot_change_an_input():
    orders = make_orders()
    before = add_features(orders)
    cut = orders["handed_at"][30]
    changed = orders.copy()
    unknown = before["known_at"] >= cut
    changed.loc[unknown, "is_late"] = ~changed.loc[unknown, "is_late"]
    after = add_features(changed)
    same = before["handed_at"] <= cut
    # Flipping results nobody knew yet must leave every earlier input the same.
    pd.testing.assert_frame_equal(before.loc[same, NUMBERS + CATEGORIES], after.loc[same, NUMBERS + CATEGORIES])
    assert not before["state_late_30d"].equals(after["state_late_30d"])


def test_days_left_counts_the_whole_promised_day():
    row = add_features(make_orders(1)).iloc[0]
    assert row["days_left"] == 10.5 and row["days_with_seller"] == 2


def test_first_order_uses_the_starting_guess():
    row = add_features(make_orders(5)).iloc[0]
    assert row["seller_orders_90d"] == 0 and row["overall_late_30d"] == 0.05


def test_flags_one_in_ten_each_month():
    scores = pd.DataFrame({"month": ["a"] * 100 + ["b"] * 50, "is_late": False,
                           "risk": list(range(100)) + list(range(50))})
    flagged = flag_top(scores, "risk")
    assert flagged[:100].sum() == 10 and flagged[100:].sum() == 5
    assert flagged[90:100].all()
