from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Budget, Category, RecurringTransaction, Transaction
from services import (apply_recurring, newest_transactions, owned_category,
                      user_categories)
from utils import PAYMENT_METHODS, TYPES, paginate, parse_amount, parse_date

transactions = Blueprint("transactions", __name__)


def own_transaction(transaction_id):
    item = Transaction.first(id=transaction_id, user_id=current_user.id)
    if item is None:
        abort(404)
    return item


def read_form():
    kind = request.form.get("type")
    method = request.form.get("payment_method")
    description = request.form.get("description", "").strip()
    if kind not in TYPES:
        raise ValueError("Choose income or expense.")
    if method not in PAYMENT_METHODS:
        raise ValueError("Choose a payment method.")
    if len(description) > 200:
        raise ValueError("Description must be 200 characters or fewer.")
    category = owned_category(current_user.id, request.form.get("category_id", type=int), kind)
    return {
        "type": kind, "payment_method": method, "description": description,
        "category_id": category.id,
        "amount": parse_amount(request.form.get("amount")),
        "date": parse_date(request.form.get("date")),
    }


def render_form(item):
    if request.method == "POST":
        values = request.form
    elif item:
        values = {
            "type": item.type, "category_id": str(item.category_id),
            "amount": str(item.amount), "date": item.date.isoformat(),
            "payment_method": item.payment_method, "description": item.description,
        }
    else:
        values = {"type": "expense", "date": date.today().isoformat()}
    return render_template(
        "transaction_form.html", item=item, values=values,
        categories=user_categories(current_user.id), methods=PAYMENT_METHODS,
    )


@transactions.route("/transactions")
@login_required
def index():
    apply_recurring(current_user.id)
    kind = request.args.get("type", "")
    category_id = request.args.get("category_id", type=int)
    search = request.args.get("q", "").strip()

    items = Transaction.all(user_id=current_user.id)
    if kind in TYPES:
        items = [t for t in items if t.type == kind]
    if category_id:
        items = [t for t in items if t.category_id == category_id]
    if search:
        items = [t for t in items if search.lower() in t.description.lower()]

    page = paginate(newest_transactions(items),
                    request.args.get("page", 1, type=int), per_page=15)

    return render_template(
        "transactions.html", page=page, kind=kind, category_id=category_id,
        search=search, categories=user_categories(current_user.id),
    )


@transactions.route("/transactions/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        try:
            db.add(Transaction(user_id=current_user.id, **read_form()))
            db.commit()
            flash("Transaction added.", "success")
            return redirect(url_for("transactions.index"))
        except ValueError as error:
            flash(str(error), "error")
    return render_form(None)


@transactions.route("/transactions/<int:transaction_id>/edit", methods=["GET", "POST"])
@login_required
def edit(transaction_id):
    item = own_transaction(transaction_id)
    if request.method == "POST":
        try:
            for field, value in read_form().items():
                setattr(item, field, value)
            db.commit()
            flash("Transaction updated.", "success")
            return redirect(url_for("transactions.index"))
        except ValueError as error:
            flash(str(error), "error")
    return render_form(item)


@transactions.route("/transactions/<int:transaction_id>/delete", methods=["POST"])
@login_required
def delete(transaction_id):
    db.delete(own_transaction(transaction_id))
    db.commit()
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions.index"))


@transactions.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        kind = request.form.get("type")
        if not name or len(name) > 60 or kind not in TYPES:
            flash("Enter a category name (up to 60 characters) and type.", "error")
        elif any(c.type == kind and c.name.lower() == name.lower()
                 for c in Category.all(user_id=current_user.id)):
            flash("That category already exists.", "error")
        else:
            db.add(Category(user_id=current_user.id, name=name, type=kind))
            db.commit()
            flash("Category added.", "success")
        return redirect(url_for("transactions.categories"))

    return render_template("categories.html", categories=user_categories(current_user.id))


@transactions.route("/categories/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id):
    category = Category.first(id=category_id, user_id=current_user.id)
    if category is None:
        abort(404)
    in_use = any(
        model.first(category_id=category.id)
        for model in (Transaction, Budget, RecurringTransaction)
    )
    if in_use:
        flash("This category is in use, so it cannot be deleted.", "error")
    else:
        db.delete(category)
        db.commit()
        flash("Category deleted.", "success")
    return redirect(url_for("transactions.categories"))
