"""Spending analysis: summaries, charts, unusual-transaction detection and tips."""
import base64
from io import BytesIO

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

from utils import money

COLUMNS = ["id", "date", "type", "amount", "category", "description"]
MIN_FOR_DETECTION = 10


def build_frame(records):
    frame = pd.DataFrame(records, columns=COLUMNS)
    frame["date"] = pd.to_datetime(frame["date"])
    frame["amount"] = frame["amount"].astype(float)
    return frame


def _month_rows(frame, period):
    return frame[frame["date"].dt.to_period("M") == period]


def _total(rows, kind):
    return float(rows.loc[rows["type"] == kind, "amount"].sum())


def monthly_summary(frame, today):
    rows = _month_rows(frame, pd.Period(today, freq="M"))
    income, expense = _total(rows, "income"), _total(rows, "expense")
    savings = income - expense
    return {
        "income": income, "expense": expense, "savings": savings,
        "savings_rate": round(savings * 100 / income) if income else None,
        "balance": _total(frame, "income") - _total(frame, "expense"),
    }


def find_unusual(frame, limit=10):
    """Isolation Forest, keeping only expenses well above their category's usual size."""
    expenses = frame[frame["type"] == "expense"].copy()
    if len(expenses) < MIN_FOR_DETECTION:
        return []

    typical = expenses.groupby("category")["amount"].transform("median")
    counts = expenses.groupby("category")["amount"].transform("size")
    # With very few entries in a category, compare against all expenses instead.
    expenses["typical"] = typical.where(counts >= 3, expenses["amount"].median())
    expenses["ratio"] = expenses["amount"] / expenses["typical"]
    features = np.column_stack([np.log1p(expenses["amount"]), np.log(expenses["ratio"])])

    model = IsolationForest(n_estimators=200, contamination="auto", random_state=42)
    expenses["outlier"] = model.fit_predict(features) == -1
    flagged = expenses[expenses["outlier"] & (expenses["ratio"] >= 2)]
    flagged = flagged.sort_values("ratio", ascending=False).head(limit)

    return [
        {"date": row.date.date(), "category": row.category,
         "description": row.description, "amount": row.amount,
         "typical": row.typical, "ratio": round(row.ratio, 1)}
        for row in flagged.itertuples()
    ]


def forecast_expense(frame, today):
    """Estimate this month's spending from the trend of earlier complete months."""
    current = pd.Period(today, freq="M")
    past = frame[(frame["type"] == "expense") & (frame["date"].dt.to_period("M") < current)]
    if past.empty:
        return None
    totals = past.groupby(past["date"].dt.to_period("M"))["amount"].sum()
    months = pd.period_range(totals.index.min(), current - 1, freq="M")[-12:]
    if len(months) < 3:
        return None
    values = totals.reindex(months, fill_value=0).to_numpy()
    positions = np.arange(len(values)).reshape(-1, 1)
    model = LinearRegression().fit(positions, values)
    return max(0.0, float(model.predict([[len(values)]])[0]))


def generate_insights(frame, budgets, today):
    if frame.empty:
        return ["Add your first transactions to start getting insights."]

    tips = []
    for budget in budgets:
        if budget["spent"] > budget["limit"]:
            tips.append(f"You are over your {budget['category']} budget by "
                        f"{money(budget['spent'] - budget['limit'])}.")
        elif budget["percent"] >= 80:
            tips.append(f"You have used {budget['percent']}% of your "
                        f"{budget['category']} budget.")

    summary = monthly_summary(frame, today)
    if summary["income"]:
        if summary["savings"] < 0:
            tips.append("This month you have spent more than you earned.")
        elif summary["savings_rate"] < 20:
            tips.append(f"You are saving {summary['savings_rate']}% of this month's income. "
                        "Try to work towards 20%.")
        else:
            tips.append(f"You are saving {summary['savings_rate']}% of this month's income.")

    expenses = frame[frame["type"] == "expense"]
    current = pd.Period(today, freq="M")
    now_rows = _month_rows(expenses, current)
    if not now_rows.empty:
        totals = now_rows.groupby("category")["amount"].sum()
        share = round(totals.max() * 100 / totals.sum())
        tips.append(f"{totals.idxmax()} is your biggest expense this month ({share}% of spending).")

    # Compare the same number of days in both months.
    previous = _month_rows(expenses, current - 1)
    previous = previous[previous["date"].dt.day <= today.day]
    before = previous["amount"].sum()
    if before > 0:
        change = round((now_rows["amount"].sum() - before) * 100 / before)
        if abs(change) >= 10:
            direction = "up" if change > 0 else "down"
            tips.append(f"Spending is {direction} {abs(change)}% compared with "
                        "the same days last month.")

    recent = expenses[expenses["date"] >= pd.Timestamp(today) - pd.Timedelta(days=89)]
    if len(recent) >= MIN_FOR_DETECTION:
        by_day = recent.groupby(recent["date"].dt.day_name())["amount"].sum()
        tips.append(f"In the last 90 days you spent the most on {by_day.idxmax()}s.")

    estimate = forecast_expense(frame, today)
    if estimate is not None:
        tips.append(f"Based on earlier months, expected spending this month is about "
                    f"{money(estimate)}.")

    return tips or ["Keep recording transactions to unlock more insights."]


def _to_image(figure):
    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    return base64.b64encode(buffer.getvalue()).decode()


def trend_chart(frame, today, months=6):
    periods = pd.period_range(end=pd.Period(today, freq="M"), periods=months, freq="M")
    month_of = frame["date"].dt.to_period("M")
    series = {}
    for kind in ("income", "expense"):
        mask = frame["type"] == kind
        series[kind] = (frame[mask].groupby(month_of[mask])["amount"].sum()
                        .reindex(periods, fill_value=0))
    if not (series["income"].any() or series["expense"].any()):
        return None

    figure = Figure(figsize=(8, 3.6))
    axis = figure.subplots()
    x = np.arange(months)
    axis.bar(x - 0.2, series["income"], 0.4, label="Income", color="#16a34a")
    axis.bar(x + 0.2, series["expense"], 0.4, label="Expense", color="#dc2626")
    axis.set_xticks(x, [p.strftime("%b %Y") for p in periods], fontsize=8)
    axis.set_ylabel("Amount (Rs.)")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False)
    return _to_image(figure)


def category_chart(frame, today):
    rows = _month_rows(frame[frame["type"] == "expense"], pd.Period(today, freq="M"))
    if rows.empty:
        return None
    totals = rows.groupby("category")["amount"].sum().sort_values()
    figure = Figure(figsize=(8, max(2.4, 0.45 * len(totals))))
    axis = figure.subplots()
    bars = axis.barh(totals.index.tolist(), totals.to_numpy(), color="#4f46e5")
    axis.bar_label(bars, labels=[f"{v:,.0f}" for v in totals], padding=4, fontsize=8)
    axis.set_xlabel("Amount (Rs.)")
    axis.margins(x=0.12)
    axis.spines[["top", "right"]].set_visible(False)
    return _to_image(figure)
