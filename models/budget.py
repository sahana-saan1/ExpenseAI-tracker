from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from extensions import db
from models.category import Category
from storage import Record


@dataclass(kw_only=True, eq=False)
class Budget(Record):
    table_name = "budgets"

    user_id: int
    category_id: int
    month: date  # first day of the month
    amount: Decimal

    @property
    def category(self):
        return db.get(Category, self.category_id)
