from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Budget
from routes.dashboard import budget_status, load_frame
from services import apply_recurring, owned_category, user_categories
from utils import parse_amount, parse_month

budgets = Blueprint("budgets", __name__)


@budgets.route("/budgets", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        month = parse_month(request.form.get("month"))
        try:
            category = owned_category(
                current_user.id, request.form.get("category_id", type=int), "expense")
            amount = parse_amount(request.form.get("amount"))
            budget = Budget.first(
                user_id=current_user.id, category_id=category.id, month=month)
            if budget:
                budget.amount = amount
            else:
                db.add(Budget(user_id=current_user.id, category_id=category.id,
                                      month=month, amount=amount))
            db.commit()
            flash("Budget saved.", "success")
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("budgets.index", month=month.strftime("%Y-%m")))

    apply_recurring(current_user.id)
    month = parse_month(request.args.get("month"))
    return render_template(
        "budgets.html", month=month,
        budgets=budget_status(current_user.id, month, load_frame(current_user.id)),
        categories=user_categories(current_user.id, "expense"),
    )


@budgets.route("/budgets/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete(budget_id):
    budget = Budget.first(id=budget_id, user_id=current_user.id)
    if budget is None:
        abort(404)
    month = budget.month.strftime("%Y-%m")
    db.delete(budget)
    db.commit()
    flash("Budget deleted.", "success")
    return redirect(url_for("budgets.index", month=month))
