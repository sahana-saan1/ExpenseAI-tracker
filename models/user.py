from dataclasses import dataclass, field
from datetime import datetime

from flask_login import UserMixin

from storage import Record


@dataclass(kw_only=True, eq=False)
class User(UserMixin, Record):
    table_name = "users"

    name: str
    email: str
    password_hash: str
    created_at: datetime = field(default_factory=datetime.now)
