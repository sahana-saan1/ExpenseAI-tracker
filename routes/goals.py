from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import FinancialGoal
from utils import MAX_AMOUNT, parse_amount, parse_date

goals = Blueprint("goals", __name__)


def own_goal(goal_id):
    goal = FinancialGoal.first(id=goal_id, user_id=current_user.id)
    if goal is None:
        abort(404)
    return goal


@goals.route("/goals", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            if not name or len(name) > 100:
                raise ValueError("Enter a goal name (up to 100 characters).")
            target_date = request.form.get("target_date", "").strip()
            db.add(FinancialGoal(
                user_id=current_user.id, name=name,
                target_amount=parse_amount(request.form.get("target_amount")),
                saved_amount=parse_amount(request.form.get("saved_amount") or "0",
                                          allow_zero=True),
                target_date=parse_date(target_date) if target_date else None,
            ))
            db.commit()
            flash("Goal added.", "success")
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("goals.index"))

    items = FinancialGoal.all(user_id=current_user.id)
    return render_template("goals.html", goals=items)


@goals.route("/goals/<int:goal_id>/save", methods=["POST"])
@login_required
def add_money(goal_id):
    goal = own_goal(goal_id)
    try:
        total = goal.saved_amount + parse_amount(request.form.get("amount"))
        if total > MAX_AMOUNT:
            raise ValueError("That amount is too large.")
        goal.saved_amount = total
        db.commit()
        flash("Savings added to your goal.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("goals.index"))


@goals.route("/goals/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete(goal_id):
    db.delete(own_goal(goal_id))
    db.commit()
    flash("Goal deleted.", "success")
    return redirect(url_for("goals.index"))
