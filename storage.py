"""A small file-based store. All data lives in one JSON file; no database is needed."""
import json
import os
import threading
from dataclasses import dataclass, fields
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path


def _encode(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"Cannot save a value of type {type(value).__name__}")


def _decode(kind, value):
    if value is None:
        return None
    if kind is Decimal:
        return Decimal(value)
    if kind in (date, datetime):
        return kind.fromisoformat(value)
    return value


@dataclass(kw_only=True, eq=False)
class Record:
    """Base class for everything that gets saved."""
    id: int | None = None

    @classmethod
    def all(cls, **filters):
        from extensions import db
        return [item for item in db.table(cls).values()
                if all(getattr(item, key) == value for key, value in filters.items())]

    @classmethod
    def first(cls, **filters):
        return next(iter(cls.all(**filters)), None)


class JsonStore:
    def __init__(self):
        # Held for each web request so two requests never change data at once.
        self.lock = threading.RLock()
        self.path = None
        self._tables = {}
        self._next_ids = {}

    def init_app(self, app):
        self.path = Path(app.config["DATA_FILE"])
        self.load()

    def load(self):
        self._tables, self._next_ids = {}, {}
        saved = {}
        if self.path.exists():
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        self._next_ids = saved.get("next_ids", {})
        for model in Record.__subclasses__():
            rows = {}
            for row in saved.get("tables", {}).get(model.table_name, []):
                values = {
                    field.name: _decode(_plain_type(field.type), row[field.name])
                    for field in fields(model) if field.name in row
                }
                item = model(**values)
                rows[item.id] = item
            self._tables[model.table_name] = rows

    def table(self, model):
        return self._tables[model.table_name]

    def get(self, model, item_id):
        return self.table(model).get(item_id)

    def add(self, item):
        name = item.table_name
        item.id = self._next_ids.get(name, 1)
        self._next_ids[name] = item.id + 1
        self._tables[name][item.id] = item

    def delete(self, item):
        self._tables[item.table_name].pop(item.id, None)

    def commit(self):
        data = {
            "next_ids": self._next_ids,
            "tables": {
                name: [{f.name: getattr(item, f.name) for f in fields(item)}
                       for item in rows.values()]
                for name, rows in self._tables.items()
            },
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Write a temporary file first, so a crash cannot leave half-written data.
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, default=_encode, indent=2), encoding="utf-8")
        os.replace(temporary, self.path)


def _plain_type(kind):
    """Turn 'date | None' into date."""
    options = getattr(kind, "__args__", None)
    return next(t for t in options if t is not type(None)) if options else kind
