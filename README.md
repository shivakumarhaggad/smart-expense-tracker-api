# Smart Expense Tracker API

A small REST API for tracking personal expenses, built with **Python + FastAPI**.
Data is stored in memory and mirrored to a local JSON file (`data/expenses.json`)
after every write, so there's no database dependency and data survives a
server restart.

## What it does

- `POST   /expenses`             — add an expense (`title`, `amount`, `category`, `date`)
- `GET    /expenses`             — view all expenses
- `GET    /expenses?category=X`  — filter expenses by category
- `GET    /expenses?q=text`      — **bonus:** search expenses by title (case-insensitive substring match)
- `GET    /expenses/total`       — total expenses overall and broken down by category
- `GET    /expenses/{id}`        — get a single expense
- `DELETE /expenses/{id}`        — delete an expense
- `GET    /health`               — liveness check

Because it's built on FastAPI, interactive OpenAPI/Swagger docs are also
available for free at `/docs` (and ReDoc at `/redoc`) once the server is running.

### Bonus feature chosen: search expenses

`GET /expenses?q=coffee` returns expenses whose title contains "coffee"
(case-insensitive). It can be combined with `category` in the same request.

## Project structure

```
your-repo/
  README.md
  AI_NOTES.md
  src/
    __init__.py
    main.py        # FastAPI app and route handlers
    models.py       # Pydantic request/response models
    storage.py       # In-memory store, persisted to a JSON file
  tests/
    __init__.py
    test_api.py     # pytest suite using FastAPI's TestClient
  data/
    expenses.json   # created automatically on first write
  requirements.txt
  pytest.ini
```

## Requirements

- Python 3.10+

## 1. Install dependencies

From the repo root, on a clean checkout:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Run the server

```bash
uvicorn src.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.
Swagger UI: `http://127.0.0.1:8000/docs`.

### Quick manual test

```bash
curl -X POST http://127.0.0.1:8000/expenses \
  -H "Content-Type: application/json" \
  -d '{"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-01-15"}'

curl http://127.0.0.1:8000/expenses
curl "http://127.0.0.1:8000/expenses?category=Food"
curl http://127.0.0.1:8000/expenses/total
curl -X DELETE http://127.0.0.1:8000/expenses/1
```

## 3. Run the tests

```bash
pytest
```

Tests run against a temporary JSON file (via the `EXPENSES_DATA_FILE`
environment variable, set per-test with `monkeypatch`), so running the suite
never touches or depends on `data/expenses.json`.

## Design notes

- **Storage**: `ExpenseStore` (in `src/storage.py`) keeps expenses in a Python
  list for speed and writes the full list to a JSON file after every add/delete,
  so a restart doesn't lose data. A `threading.Lock` guards writes.
- **Validation**: Pydantic models enforce that `amount > 0`, `title`/`category`
  are non-empty, and `date` is a valid ISO date (`YYYY-MM-DD`). Invalid input
  returns `422` with details of what failed.
- **IDs**: simple auto-incrementing integers, continued correctly across
  restarts by reading the max existing id from the JSON file on startup.
- **Route ordering**: `/expenses/total` is declared before `/expenses/{id}`
  so it isn't shadowed by the id path parameter.
