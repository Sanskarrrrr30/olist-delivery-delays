"""Test the late-order model month by month, the way it would really be used.

For each month: train on results known before the month began, then predict that month.
The model was chosen on the months in CHOOSE. The months in REPORT were kept for the final score.
"""
import json
import sys

import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from db import ROOT, connect
from features import CATEGORIES, NUMBERS, add_features, read_orders

CHOOSE = pd.period_range("2017-10", "2018-02", freq="M")
REPORT = pd.period_range("2018-03", "2018-08", freq="M")
FLAG_SHARE = 0.10       # the operations team can look at one order in ten


def logistic():
    numbers = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    words = OneHotEncoder(handle_unknown="ignore", min_frequency=50)
    return make_pipeline(make_column_transformer((numbers, NUMBERS), (words, CATEGORIES)),
                         LogisticRegression(max_iter=1000, alpha=10))


def boosted_trees():
    return HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=150, max_leaf_nodes=15, min_samples_leaf=100,
        l2_regularization=1.0, categorical_features="from_dtype", random_state=0)


# Rules a team could use with no model at all. A model has to beat them.
RULES = {"rule: fewest days left": "days_left", "rule: fewest spare days": "spare_days"}
MODELS = {"logistic regression": logistic, "boosted trees": boosted_trees}


def walk_forward(data, months):
    """Score every order in `months` with a model that has only seen the past."""
    parts = []
    for month in months:
        start, end = month.start_time, (month + 1).start_time
        past = data[(data["known_at"] < start) & (data["purchased_at"] >= "2017-01-01")]
        now = data[(data["handed_at"] >= start) & (data["handed_at"] < end)]
        scores = now[["order_id", "customer_state", "is_late"]].copy()
        scores["month"] = str(month)
        for name, column in RULES.items():
            scores[name] = -now[column]          # fewer days = more risk
        for name, make in MODELS.items():
            model = make().fit(past[NUMBERS + CATEGORIES], past["is_late"])
            scores[name] = model.predict_proba(now[NUMBERS + CATEGORIES])[:, 1]
        parts.append(scores)
    return pd.concat(parts, ignore_index=True)


def flag_top(scores, name):
    """Flag the riskiest 10% of each month's orders. Ties are broken in a fixed random order."""
    tie = np.random.default_rng(0).random(len(scores))
    order = scores.assign(tie=tie).sort_values([name, "tie"], ascending=False)
    place = order.groupby("month").cumcount()
    size = order.groupby("month")["is_late"].transform("size")
    return (place < size * FLAG_SHARE).reindex(scores.index)


def measure(scores, name):
    flagged = flag_top(scores, name)
    late = scores["is_late"].astype(bool)
    by_month = [roc_auc_score(g["is_late"], g[name]) for _, g in scores.groupby("month")]
    return {
        "auc_monthly_mean": round(float(np.mean(by_month)), 3),
        "average_precision": round(float(average_precision_score(late, scores[name])), 3),
        "flagged_orders": int(flagged.sum()),
        "late_among_flagged_pct": round(100 * float(late[flagged].mean()), 1),
        "late_orders_caught_pct": round(100 * float(flagged[late].mean()), 1),
    }


def report(scores):
    return {"orders": len(scores), "late_orders": int(scores["is_late"].sum()),
            "late_pct": round(100 * float(scores["is_late"].mean()), 1),
            "models": {n: measure(scores, n) for n in [*RULES, *MODELS]}}


def main():
    with connect() as conn:
        data = add_features(read_orders(conn))
    result = {"choose": report(walk_forward(data, CHOOSE))}
    print(json.dumps(result["choose"], indent=1))
    if "--final" not in sys.argv:
        print("Run with --final to score the months kept for the end.")
        return
    winner = max(MODELS, key=lambda n: result["choose"]["models"][n]["late_orders_caught_pct"])
    scores = walk_forward(data, REPORT)
    result["report"] = report(scores)
    result["winner"] = winner
    flagged = flag_top(scores, winner)
    result["by_month"] = [
        {"month": m, "orders": len(g), "late_pct": round(100 * float(g["is_late"].mean()), 1),
         "auc": round(float(roc_auc_score(g["is_late"], g[winner])), 3),
         "late_among_flagged_pct": round(100 * float(g["is_late"][flagged[g.index]].mean()), 1),
         "caught_pct": round(100 * float(flagged[g.index][g["is_late"].astype(bool)].mean()), 1)}
        for m, g in scores.groupby("month")]
    final = MODELS["logistic regression"]().fit(data[NUMBERS + CATEGORIES], data["is_late"])
    weights = final[-1].coef_[0][:len(NUMBERS)]
    result["weights"] = {n: round(float(w), 2) for n, w in
                         sorted(zip(NUMBERS, weights), key=lambda p: -abs(p[1]))}
    (ROOT / "docs" / "model_results.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("winner", "report", "by_month", "weights")}, indent=1))


if __name__ == "__main__":
    main()
