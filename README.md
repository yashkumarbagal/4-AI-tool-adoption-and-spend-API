# AI Tool Adoption and Spend API

A data-driven service for analyzing **AI tool adoption, licence usage, and spending** using organization, employee, licence, pricing, and activity data.

## 1. Project Overview

This project processes five raw CSV files, validates and cleans the data, and provides an API for analyzing AI tool adoption and spending.

**Key features:**
- Data cleaning and validation using Python and Pandas.
- Separate storage for cleaned and rejected records.
- Licence and pricing data validation.
- API endpoints that follow the assignment's API contract.
- Automated tests that run without network access.

## 2. Project Structure

```text
project/
├── data/
│   ├── raw/                  # Original CSV files
│   └── cleaned/              # Cleaned data and quality report
│       └── rejected/         # Invalid records
├── tests/                    # Automated tests
├── clean_data.py             # Data cleaning script
├── main.py                   # API application
├── requirements.txt          # Python dependencies
├── README.md
├── DATA.md
├── NOTES.md
└── AI.md
```

*Note: Update filenames in this structure if your actual repository uses different names.*

## 3. Requirements

- **Python 3.10 or later**
- pip
- The five input CSV files in `data/raw/`

## 4. Installation and Run

Run the following commands from the project root.

### Step 1: Create a virtual environment

```bash
python -m venv .venv
```

### Step 2: Activate the environment

**Windows:**
```bash
.venv\Scripts\activate
```

**Linux / macOS:**
```bash
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Clean the input data

```bash
python clean_data.py
```

This generates the cleaned CSV files, rejected records, and `cleaning_report.csv`.

### Step 5: Start the API service

```bash
uvicorn main:app --reload
```

Once the service starts, open:

- **API documentation:** `http://127.0.0.1:8000/docs`
- **Base URL:** `http://127.0.0.1:8000`

Use the interactive API documentation to explore and test the available endpoints.

## 5. Run Tests

Execute the test suite from the project root:

```bash
python -m pytest -v
```

**Important:** Tests should use local test data and must not require network access.

## 6. Data Handling

| Directory / File | Purpose |
|---|---|
| `data/raw/` | Original input data |
| `data/cleaned/` | Validated and cleaned CSV files |
| `data/cleaned/rejected/` | Records that failed validation |
| `cleaning_report.csv` | Summary of raw, cleaned, and rejected records |

**Key rules:**
- Blank `revoked_on` means the licence is still active.
- Missing licence prices remain unknown, not zero.
- Invalid records are isolated for inspection.

See [DATA.md](DATA.md) for detailed cleaning rules and test design.

## 7. Additional Documentation

- **[DATA.md](DATA.md):** Data sources, cleaning decisions, and test design.
- **[NOTES.md](NOTES.md):** Decisions, limitations, and future improvements.
- **[AI.md](AI.md):** AI tools used and their contributions.

## 8. Design Principles

- **Correctness:** Follow the assignment's metric definitions and API contract.
- **Data quality:** Validate inputs and handle invalid records explicitly.
- **Traceability:** Preserve rejected records for review.
- **Reproducibility:** Provide clear setup instructions and offline tests.
