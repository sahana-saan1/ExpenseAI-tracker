from dataclasses import dataclass

from storage import Record


@dataclass(kw_only=True, eq=False)
class Category(Record):
    table_name = "categories"

    user_id: int
    name: str
    type: str  # income / expense
