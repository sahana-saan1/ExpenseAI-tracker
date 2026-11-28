from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from storage import Record


@dataclass(kw_only=True, eq=False)
class FinancialGoal(Record):
    table_name = "financial_goals"

    user_id: int
    name: str
    target_amount: Decimal
    saved_amount: Decimal = Decimal("0")
    target_date: date | None = None

    @property
    def progress(self):
        return min(100, int(self.saved_amount * 100 / self.target_amount))
