"""Test suite for the Smart Expense Tracker API.

Each test gets a fresh FastAPI app instance backed by a throwaway JSON file
in pytest's tmp_path, so tests never touch the real data/expenses.json file
and never leak state between each other.
"""
import importlib
import sys

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    data_file = tmp_path / "expenses.json"
    monkeypatch.setenv("EXPENSES_DATA_FILE", str(data_file))

    # Force a clean re-import so a brand new (empty) ExpenseStore is created
    # against the temp data file for this test.
    for mod in ("src.main", "src.storage", "src.models"):
        sys.modules.pop(mod, None)

    import src.main as main_module

    importlib.reload(main_module)
    return TestClient(main_module.app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_add_expense(client):
    payload = {"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"}
    r = client.post("/expenses", json=payload)
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1
    assert body["title"] == "Coffee"
    assert body["amount"] == 4.5
    assert body["category"] == "Food"
    assert body["date"] == "2026-01-15"


def test_add_expense_missing_field_rejected(client):
    r = client.post("/expenses", json={"title": "Coffee", "amount": 4.5, "date": "2026-01-15"})
    assert r.status_code == 422


def test_add_expense_negative_amount_rejected(client):
    r = client.post("/expenses", json={"title": "Bad", "amount": -5, "category": "Food", "date": "2026-01-15"})
    assert r.status_code == 422


def test_list_all_expenses(client):
    client.post("/expenses", json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"title": "Bus ticket", "amount": 2.0, "category": "Transport", "date": "2026-01-16"})

    r = client.get("/expenses")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_filter_by_category(client):
    client.post("/expenses", json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"title": "Bus ticket", "amount": 2.0, "category": "Transport", "date": "2026-01-16"})
    client.post("/expenses", json={"title": "Lunch", "amount": 10.0, "category": "food", "date": "2026-01-17"})

    r = client.get("/expenses", params={"category": "Food"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 2
    assert all(e["category"].lower() == "food" for e in data)


def test_search_by_title_bonus_feature(client):
    client.post("/expenses", json={"title": "Morning Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"title": "Bus ticket", "amount": 2.0, "category": "Transport", "date": "2026-01-16"})

    r = client.get("/expenses", params={"q": "coffee"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert "Coffee" in data[0]["title"]


def test_total_overall_and_by_category(client):
    client.post("/expenses", json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"title": "Lunch", "amount": 10.5, "category": "Food", "date": "2026-01-16"})
    client.post("/expenses", json={"title": "Bus ticket", "amount": 2.0, "category": "Transport", "date": "2026-01-16"})

    r = client.get("/expenses/total")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 17.0
    assert data["by_category"]["Food"] == 15.0
    assert data["by_category"]["Transport"] == 2.0


def test_get_single_expense(client):
    created = client.post(
        "/expenses", json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"}
    ).json()

    r = client.get(f"/expenses/{created['id']}")
    assert r.status_code == 200
    assert r.json()["title"] == "Coffee"


def test_get_nonexistent_expense_returns_404(client):
    r = client.get("/expenses/999")
    assert r.status_code == 404


def test_delete_expense(client):
    created = client.post(
        "/expenses", json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"}
    ).json()

    r = client.delete(f"/expenses/{created['id']}")
    assert r.status_code == 204

    r = client.get(f"/expenses/{created['id']}")
    assert r.status_code == 404


def test_delete_nonexistent_expense_returns_404(client):
    r = client.delete("/expenses/999")
    assert r.status_code == 404


def test_data_persists_to_json_file(client, tmp_path):
    client.post("/expenses", json={"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"})

    data_file = tmp_path / "expenses.json"
    assert data_file.exists()

    # A brand-new store reading the same file should see the persisted expense.
    from src.storage import ExpenseStore

    reloaded = ExpenseStore(str(data_file))
    assert len(reloaded.get_all()) == 1
    assert reloaded.get_all()[0].title == "Coffee"
