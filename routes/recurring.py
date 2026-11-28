from datetime import date, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import RecurringTransaction
from services import apply_recurring, owned_category, user_categories
from utils import FREQUENCIES, PAYMENT_METHODS, occurrence, parse_amount, parse_date

recurring = Blueprint("recurring", __name__)


def own_item(item_id):
    item = RecurringTransaction.first(id=item_id, user_id=current_user.id)
    if item is None:
        abort(404)
    return item


@recurring.route("/recurring", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        try:
            description = request.form.get("description", "").strip()
            frequency = request.form.get("frequency")
            method = request.form.get("payment_method")
            if not description or len(description) > 200:
                raise ValueError("Enter a description (up to 200 characters).")
            if frequency not in FREQUENCIES or method not in PAYMENT_METHODS:
                raise ValueError("Choose a frequency and payment method.")
            category = owned_category(
                current_user.id, request.form.get("category_id", type=int))
            start = parse_date(request.form.get("start_date"))
            if start < date.today() - timedelta(days=366):
                raise ValueError("Start date can be at most one year in the past.")
            db.add(RecurringTransaction(
                user_id=current_user.id, category_id=category.id, type=category.type,
                amount=parse_amount(request.form.get("amount")), description=description,
                payment_method=method, frequency=frequency,
                start_date=start, next_date=start,
            ))
            db.commit()
            apply_recurring(current_user.id)
            flash("Recurring transaction saved.", "success")
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("recurring.index"))

    apply_recurring(current_user.id)
    items = sorted(RecurringTransaction.all(user_id=current_user.id),
                   key=lambda item: item.next_date)
    return render_template(
        "recurring.html", items=items, categories=user_categories(current_user.id),
        methods=PAYMENT_METHODS, frequencies=FREQUENCIES, today=date.today(),
    )


@recurring.route("/recurring/<int:item_id>/toggle", methods=["POST"])
@login_required
def toggle(item_id):
    item = own_item(item_id)
    item.active = not item.active
    if item.active:
        # Skip the dates that passed while it was paused.
        while item.next_date < date.today():
            item.runs += 1
            item.next_date = occurrence(item.start_date, item.frequency, item.runs)
    db.commit()
    flash("Resumed." if item.active else "Paused.", "success")
    return redirect(url_for("recurring.index"))


@recurring.route("/recurring/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    db.delete(own_item(item_id))
    db.commit()
    flash("Recurring transaction deleted.", "success")
    return redirect(url_for("recurring.index"))
