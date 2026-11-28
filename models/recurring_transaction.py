from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from extensions import db
from models.category import Category
from storage import Record


@dataclass(kw_only=True, eq=False)
class RecurringTransaction(Record):
    table_name = "recurring_transactions"

    user_id: int
    category_id: int
    type: str
    amount: Decimal
    description: str
    payment_method: str
    frequency: str
    start_date: date
    next_date: date
    runs: int = 0
    active: bool = True

    @property
    def category(self):
        return db.get(Category, self.category_id)
