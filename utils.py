"""Small shared helpers: form validation, dates and money formatting."""
import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from types import SimpleNamespace

TYPES = ("expense", "income")
PAYMENT_METHODS = ("UPI", "Cash", "Debit Card", "Credit Card", "Bank Transfer", "Other")
FREQUENCIES = ("daily", "weekly", "monthly", "yearly")
MAX_AMOUNT = Decimal("9999999999.99")


def parse_amount(value, allow_zero=False):
    try:
        amount = Decimal((value or "").strip().replace(",", ""))
        if not amount.is_finite():
            raise ValueError("Enter a valid amount.")
        if amount > MAX_AMOUNT:
            raise ValueError("That amount is too large.")
        amount = amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValueError("Enter a valid amount.")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValueError("Amount must be greater than zero.")
    return amount


def parse_date(value):
    try:
        parsed = datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Enter a valid date.")
    if not 2000 <= parsed.year <= 2100:
        raise ValueError("Enter a date between 2000 and 2100.")
    return parsed


def parse_month(value):
    """'YYYY-MM' -> first day of that month. Falls back to the current month."""
    try:
        return parse_date(f"{value}-01")
    except ValueError:
        return date.today().replace(day=1)


def add_months(day, months):
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def occurrence(start, frequency, number):
    """Date of the n-th repeat, counted from the start date (keeps month-end days)."""
    if frequency == "daily":
        return start + timedelta(days=number)
    if frequency == "weekly":
        return start + timedelta(weeks=number)
    if frequency == "monthly":
        return add_months(start, number)
    return add_months(start, number * 12)


def money(value):
    """Format with Indian digit grouping, e.g. ₹12,34,567.50"""
    number = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    sign = "-" if number < 0 else ""
    whole, fraction = f"{abs(number):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while head:
            groups.insert(0, head[-2:])
            head = head[:-2]
        whole = ",".join(groups + [tail])
    return f"{sign}₹{whole}.{fraction}"


def paginate(items, page, per_page):
    pages = max(1, -(-len(items) // per_page))
    page = min(max(1, page), pages)
    start = (page - 1) * per_page
    return SimpleNamespace(
        items=items[start:start + per_page], page=page, pages=pages,
        has_prev=page > 1, has_next=page < pages,
        prev_num=page - 1, next_num=page + 1,
    )
