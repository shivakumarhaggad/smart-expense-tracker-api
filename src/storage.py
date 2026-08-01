"""Simple persistence layer for expenses.

Expenses are kept in memory for fast access and mirrored to a JSON file on
disk after every write, so data survives server restarts. No database is
required, per the assignment brief.
"""
import json
import os
import threading
from typing import List, Optional

from .models import Expense, ExpenseCreate


class ExpenseStore:
    """Thread-safe store for expenses, backed by a JSON file."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self._lock = threading.Lock()
        self._expenses: List[Expense] = []
        self._next_id = 1
        self._load()

    # -- persistence -------------------------------------------------
    def _load(self) -> None:
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r") as f:
                    raw = json.load(f)
                self._expenses = [Expense(**item) for item in raw]
            except (json.JSONDecodeError, ValueError, TypeError):
                # Corrupt or empty file: start fresh rather than crash the app.
                self._expenses = []
        else:
            self._expenses = []

        self._next_id = (max((e.id for e in self._expenses), default=0)) + 1

    def _save(self) -> None:
        directory = os.path.dirname(self.file_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(self.file_path, "w") as f:
            json.dump(
                [json.loads(e.model_dump_json()) for e in self._expenses],
                f,
                indent=2,
            )

    # -- CRUD ----------------------------------------------------------
    def add(self, data: ExpenseCreate) -> Expense:
        with self._lock:
            expense = Expense(id=self._next_id, **data.model_dump())
            self._expenses.append(expense)
            self._next_id += 1
            self._save()
            return expense

    def get_all(self) -> List[Expense]:
        return list(self._expenses)

    def get_by_id(self, expense_id: int) -> Optional[Expense]:
        return next((e for e in self._expenses if e.id == expense_id), None)

    def filter_by_category(self, category: str) -> List[Expense]:
        return [e for e in self._expenses if e.category.lower() == category.lower()]

    def search(self, query: str) -> List[Expense]:
        """Bonus feature: case-insensitive substring search on title."""
        q = query.lower()
        return [e for e in self._expenses if q in e.title.lower()]

    def delete(self, expense_id: int) -> bool:
        with self._lock:
            existing = self.get_by_id(expense_id)
            if existing is None:
                return False
            self._expenses = [e for e in self._expenses if e.id != expense_id]
            self._save()
            return True

    # -- aggregation -----------------------------------------------------
    def total(self) -> float:
        return round(sum(e.amount for e in self._expenses), 2)

    def total_by_category(self) -> dict:
        totals: dict = {}
        for e in self._expenses:
            totals[e.category] = round(totals.get(e.category, 0) + e.amount, 2)
        return totals
