"""Pydantic models for the Smart Expense Tracker API."""
from datetime import date as date_type

from pydantic import BaseModel, Field


class ExpenseCreate(BaseModel):
    """Payload used when creating a new expense."""

    title: str = Field(..., min_length=1, max_length=200, description="Short description of the expense")
    amount: float = Field(..., gt=0, description="Expense amount, must be greater than 0")
    category: str = Field(..., min_length=1, max_length=100, description="Category e.g. Food, Transport")
    date: date_type = Field(..., description="Date the expense was incurred (YYYY-MM-DD)")


class Expense(ExpenseCreate):
    """A stored expense, including its generated id."""

    id: int
