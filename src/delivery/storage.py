"""Storage layer for persisting and retrieving delivery orders."""

import json
from pathlib import Path
from typing import Protocol

from .models import OrderRecord


class OrderStorage(Protocol):
    """Protocol implemented by order persistence backends."""

    def save(self, order: OrderRecord) -> None:
        """Persist a single order record."""

    def list_all(self) -> list[dict[str, object]]:
        """Return all stored order records as dictionaries."""


class InMemoryOrderStorage:
    """In-memory order storage suitable for tests and ephemeral runs."""

    def __init__(self) -> None:
        self._orders: list[dict[str, object]] = []

    def save(self, order: OrderRecord) -> None:
        self._orders.append(order.to_dict())

    def list_all(self) -> list[dict[str, object]]:
        return list(self._orders)


class JsonOrderStorage:
    """JSON file storage using context managers and explicit error handling."""

    def __init__(self, path: Path | str = "orders.json") -> None:
        self.path = Path(path)

    def save(self, order: OrderRecord) -> None:
        orders = self.list_all()
        orders.append(order.to_dict())
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(orders, file, ensure_ascii=False, indent=2)

    def list_all(self) -> list[dict[str, object]]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as err:
            raise ValueError(f"Corrupted order storage file: {self.path}") from err
        if not isinstance(data, list):
            raise ValueError(f"Expected a JSON list in storage file: {self.path}")
        return data
