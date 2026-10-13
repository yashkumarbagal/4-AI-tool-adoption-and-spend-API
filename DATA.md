# 📊 Data Sources & Cleaning

## 📁 1. Data Sources

The project uses only the five CSV files supplied with the assignment. Data cleaning is performed using **Python and Pandas**.

| File | Purpose |
|---|---|
| `people.csv` | User and employee information |
| `org_units.csv` | Organisation hierarchy |
| `seats.csv` | Licence assignments and revocation dates |
| `price_list.csv` | Monthly licence prices |
| `activity_events.csv` | AI tool usage events |

## 🔄 2. Data Cleaning Workflow

```mermaid
flowchart TD
    A["📂 data/raw/"] --> B["🐍 clean_data.py"]
    B --> C["🔍 Validate and Standardise"]
    C --> D["✅ data/cleaned/"]
    C --> E["⚠️ data/cleaned/rejected/"]
    B --> F["📄 cleaning_report.csv"]
    G["📂 data/raw/"] --> H["🐍 app/cleaning.py"]
    H --> I["📊 FastAPI Analytics"]
```

## 🧹 3. Cleaning Rules

| File | Cleaning Performed |
|---|---|
| `org_units.csv` | Standardises IDs and levels, trims whitespace, checks duplicate IDs and parent references. |
| `people.csv` | Standardises user and organisation IDs, formats roles and locations, validates organisation references. |
| `price_list.csv` | Standardises tool names and tiers, converts prices to numeric values, rejects duplicate tool-tier combinations and negative prices. |
| `seats.csv` | Standardises identifiers, validates grant and revocation dates, checks users and tool-tier combinations. |
| `activity_events.csv` | Standardises identifiers and event types, validates timestamps and references, removes exact duplicates. |

### Important Data Rules

- 👥 **Active licences:** A blank `revoked_on` means the licence has not been revoked.
- 💰 **Missing prices:** Unknown prices remain missing; they are not replaced with zero.
- 🔍 **Duplicates:** Exact duplicates are removed where implemented.
- 📅 **Date validation:** Invalid grant dates, timestamps, and inconsistent revocation dates are rejected.
- ⚠️ **Rejected records:** Invalid records are saved separately for inspection.

## 📂 4. Where Is the Cleaned Data Stored?

Your `clean_data.py` script creates these folders automatically:

```text
data/
├── raw/
│   ├── people.csv
│   ├── org_units.csv
│   ├── seats.csv
│   ├── price_list.csv
│   └── activity_events.csv
│
└── cleaned/
    ├── people.csv
    ├── org_units.csv
    ├── seats.csv
    ├── price_list.csv
    ├── activity_events.csv
    ├── cleaning_report.csv
    │
    └── rejected/
        ├── people.csv
        ├── org_units.csv
        ├── seats.csv
        ├── price_list.csv
        └── activity_events.csv
```

**Output locations:**

- ✅ `data/cleaned/` — cleaned versions of the five CSV files.
- ⚠️ `data/cleaned/rejected/` — rejected records for each source file, when any exist.
- 📄 `data/cleaned/cleaning_report.csv` — summary of raw rows, clean rows, rejected rows, remaining exact duplicates, and missing cells.

## 📈 5. Data Quality Report

The cleaning script generates `cleaning_report.csv` automatically after processing all five files.

| Column | Meaning |
|---|---|
| `file` | Source filename |
| `raw_rows` | Number of original rows |
| `clean_rows` | Number of rows in the cleaned file |
| `rejected_rows` | Number of rows saved in the rejected file |
| `remaining_exact_duplicates` | Exact duplicates remaining in cleaned data |
| `missing_cells` | Total missing cells in cleaned data |

The report helps identify data-quality issues and verify the cleaning pipeline.


## 🔮 6. Future Scope

- Add tests for revoked and re-granted licence periods.
- Verify spending calculations and currency rounding.
- Add end-to-end tests using replacement CSV files.
- Improve data-quality reporting.
- Consider monthly trends, idle-licence alerts, authentication, and database storage if required.

  
## 🧪 7. Test Design

Tests should cover:

- 📅 Valid and invalid dates.
- 🏢 Organisation references and hierarchy.
- 👥 Active and revoked licences.
- 💰 Missing prices and spending calculations.
- 🔍 Duplicate records and invalid references.
- 🔌 API responses and error handling.


Run tests locally:

```bash
python -m pytest -q
```

All tests are designed to run without network access.

---

**Goal:** Convert the supplied CSV exports into clean, validated, and auditable data for AI tool adoption and spending analytics.
