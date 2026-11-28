"""Database logic shared by several routes."""
from datetime import date

from extensions import db
from models import Category, RecurringTransaction, Transaction
from utils import occurrence

DEFAULT_CATEGORIES = {
    "expense": ["Food", "Transport", "Rent", "Utilities", "Shopping",
                "Health", "Education", "Entertainment", "Other"],
    "income": ["Salary", "Pocket Money", "Freelance", "Interest", "Other"],
}


def create_default_categories(user_id):
    for kind, names in DEFAULT_CATEGORIES.items():
        for name in names:
            db.add(Category(user_id=user_id, name=name, type=kind))


def user_categories(user_id, kind=None):
    filters = {"user_id": user_id}
    if kind:
        filters["type"] = kind
    return sorted(Category.all(**filters), key=lambda c: (c.type, c.name.lower()))


def owned_category(user_id, category_id, kind=None):
    category = db.get(Category, category_id)
    if (category is None or category.user_id != user_id
            or (kind and category.type != kind)):
        raise ValueError("Choose a valid category.")
    return category


def newest_transactions(items):
    return sorted(items, key=lambda t: (t.date, t.id), reverse=True)


def apply_recurring(user_id, today=None):
    """Create the transactions for every recurring entry that is due."""
    today = today or date.today()
    changed = False
    for item in RecurringTransaction.all(user_id=user_id, active=True):
        while item.next_date <= today:
            db.add(Transaction(
                user_id=user_id, category_id=item.category_id, type=item.type,
                amount=item.amount, description=item.description,
                payment_method=item.payment_method, date=item.next_date,
            ))
            item.runs += 1
            item.next_date = occurrence(item.start_date, item.frequency, item.runs)
            changed = True
    if changed:
        db.commit()
