"""Smart Expense Tracker API.

A small REST API for tracking personal expenses. Data is stored in memory
and persisted to a local JSON file (no database required).
"""
import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query

from .models import Expense, ExpenseCreate
from .storage import ExpenseStore

# Location of the JSON data file. Overridable via env var, mainly so tests
# can point the app at a throwaway temp file instead of the real data file.
DATA_FILE = os.getenv(
    "EXPENSES_DATA_FILE",
    os.path.join(os.path.dirname(__file__), "..", "data", "expenses.json"),
)

app = FastAPI(
    title="Smart Expense Tracker API",
    version="1.0.0",
    description="A simple REST API to add, list, filter, total, search, and delete personal expenses.",
)

store = ExpenseStore(DATA_FILE)


@app.get("/health", tags=["meta"])
def health():
    """Basic liveness check."""
    return {"status": "ok"}


@app.post("/expenses", response_model=Expense, status_code=201, tags=["expenses"])
def add_expense(expense: ExpenseCreate):
    """Add a new expense."""
    return store.add(expense)


@app.get("/expenses", response_model=List[Expense], tags=["expenses"])
def list_expenses(
    category: Optional[str] = Query(None, description="Filter by category (case-insensitive)"),
    q: Optional[str] = Query(None, description="Search expenses by title, case-insensitive (bonus feature)"),
):
    """View all expenses, optionally filtered by category and/or searched by title."""
    expenses = store.get_all()
    if category:
        expenses = [e for e in expenses if e.category.lower() == category.lower()]
    if q:
        ql = q.lower()
        expenses = [e for e in expenses if ql in e.title.lower()]
    return expenses


# NOTE: this route must be declared before /expenses/{expense_id} so that
# "/expenses/total" isn't swallowed by the int path-parameter route.
@app.get("/expenses/total", tags=["expenses"])
def get_total():
    """Calculate total expenses overall and broken down by category."""
    return {"total": store.total(), "by_category": store.total_by_category()}


@app.get("/expenses/{expense_id}", response_model=Expense, tags=["expenses"])
def get_expense(expense_id: int):
    """Get a single expense by id."""
    expense = store.get_by_id(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense


@app.delete("/expenses/{expense_id}", status_code=204, tags=["expenses"])
def delete_expense(expense_id: int):
    """Delete an expense by id."""
    deleted = store.delete(expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Expense not found")
    return None
