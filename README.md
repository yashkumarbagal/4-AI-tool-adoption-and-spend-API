# AI Tool Adoption and Spend API

A **local-only FastAPI service** that analyzes AI tool adoption, licence usage, and spending at Helix Labs using five supplied CSV exports. It provides a REST API and a single-page HTML interface.

## 1. Key Features

- **Adoption analytics:** Measures licence usage and active users.
- **Spend analytics:** Calculates total spend, idle spend, and cost per active user.
- **Organization filtering:** Includes the selected organization and its descendants.
- **Data validation:** Processes supplied CSV files and generates cleaned data.
- **Offline testing:** Runs automated tests without network access.

## 2. Project Structure

```text
project/
├── data/
│   ├── raw/                  # Original CSV exports
│   └── cleaned/              # Cleaned data and quality report
│       └── rejected/         # Rejected records
├── tests/                    # Automated tests and fixtures
├── clean_data.py             # Data cleaning pipeline
├── main.py                   # FastAPI application
├── run.py                    # One-command launcher
├── requirements.txt          # Python dependencies
├── README.md
├── DATA.md
├── NOTES.md
└── AI.md
```

*Note: File names should match the actual repository.*

## 3. Requirements

- **Python 3.10 or newer**
- pip
- The five supplied CSV files in `data/raw/`

The first run requires dependencies to be available through pip or a local package cache. After installation, the service makes **no external network or API calls at request time**.

## 4. Install and Run

From the repository root, execute:

```bash
python run.py
```

The launcher is designed to:

1. Create a project-local `.venv`.
2. Install the required dependencies.
3. Clean the supplied CSV files.
4. Start the service on **port 8000**.

**Keep the terminal open** while using the application.

### Access the application

- **Web interface:** http://127.0.0.1:8000/
- **Interactive API documentation:** http://127.0.0.1:8000/docs
- **Health check:** http://127.0.0.1:8000/health

## 5. API Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Checks whether the service is running. |
| `GET /api/summary?from=YYYY-MM-DD&to=YYYY-MM-DD&org=ORG05` | Returns overall adoption and spending metrics. |
| `GET /api/tools?from=YYYY-MM-DD&to=YYYY-MM-DD&org=ORG05` | Returns metrics for tools A through E in the required order. |

**Query parameters:**
- `from` and `to`: Required, inclusive date range.
- `org`: Optional organization filter that includes all descendants.

**Error handling:**
- Invalid dates or reversed date ranges return **HTTP 422**.
- Unknown organization IDs return **HTTP 404**.

## 6. Run Tests Offline

After the initial setup, stop the server with **Ctrl+C** and run:

```bash
python -m pytest -q
```

**Tests use FastAPI's in-process test client and local fixture data. They must run without network access.**

## 7. Additional Documentation

- **[DATA.md](DATA.md)** — Data sources, cleaning rules, quality findings, and test design.
- **[NOTES.md](NOTES.md)** — Design decisions, trade-offs, limitations, and future improvements.
- **[AI.md](AI.md)** — AI tools used and how they contributed to the project.

---

**Quick start:** Run `python run.py`, open the application at `http://127.0.0.1:8000/`, and execute `python -m pytest -q` to verify the service.
