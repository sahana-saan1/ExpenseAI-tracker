from dataclasses import dataclass, field
from datetime import date as Date, datetime
from decimal import Decimal

from extensions import db
from models.category import Category
from storage import Record


@dataclass(kw_only=True, eq=False)
class Transaction(Record):
    table_name = "transactions"

    user_id: int
    category_id: int
    type: str
    amount: Decimal
    payment_method: str
    date: Date
    description: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def category(self):
        return db.get(Category, self.category_id)
