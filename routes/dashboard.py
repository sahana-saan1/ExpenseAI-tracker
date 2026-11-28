from datetime import date

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from ml.insights import (build_frame, category_chart, find_unusual, generate_insights,
                         monthly_summary, trend_chart)
from models import Budget, FinancialGoal, Transaction
from services import apply_recurring, newest_transactions

dashboard = Blueprint("dashboard", __name__)


def load_frame(user_id):
    rows = Transaction.all(user_id=user_id)
    return build_frame([
        {"id": t.id, "date": t.date, "type": t.type, "amount": float(t.amount),
         "category": t.category.name, "description": t.description}
        for t in rows
    ])


def budget_status(user_id, month, frame):
    spent = {}
    if not frame.empty:
        rows = frame[(frame["type"] == "expense")
                     & (frame["date"].dt.year == month.year)
                     & (frame["date"].dt.month == month.month)]
        spent = rows.groupby("category")["amount"].sum().to_dict()

    result = []
    for budget in Budget.all(user_id=user_id, month=month):
        used = round(spent.get(budget.category.name, 0), 2)
        limit = float(budget.amount)
        result.append({
            "id": budget.id, "category": budget.category.name,
            "limit": limit, "spent": used, "remaining": limit - used,
            "percent": int(used * 100 / limit),
        })
    return sorted(result, key=lambda item: item["percent"], reverse=True)


@dashboard.route("/dashboard")
@login_required
def index():
    apply_recurring(current_user.id)
    frame = load_frame(current_user.id)
    today = date.today()
    budgets = budget_status(current_user.id, today.replace(day=1), frame)
    recent = newest_transactions(Transaction.all(user_id=current_user.id))[:6]

    return render_template(
        "dashboard.html",
        month_name=today.strftime("%B %Y"),
        summary=monthly_summary(frame, today),
        budgets=budgets,
        goals=FinancialGoal.all(user_id=current_user.id)[:4],
        recent=recent,
        insights=generate_insights(frame, budgets, today)[:4],
    )


@dashboard.route("/analytics")
@login_required
def analytics():
    apply_recurring(current_user.id)
    frame = load_frame(current_user.id)
    today = date.today()
    budgets = budget_status(current_user.id, today.replace(day=1), frame)

    return render_template(
        "analytics.html",
        summary=monthly_summary(frame, today),
        trend=trend_chart(frame, today),
        categories=category_chart(frame, today),
        insights=generate_insights(frame, budgets, today),
        unusual=find_unusual(frame),
    )
