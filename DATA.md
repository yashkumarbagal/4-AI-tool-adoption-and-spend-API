# Data Sources and Cleaning

## 1. Data Sources

The project uses **five CSV files** provided with the assignment. They contain organization details, employee information, AI tool licences, pricing, and usage events.

Raw files are stored in `data/raw/` and processed using **Python and Pandas**.

## 2. Data Cleaning Process

Each file follows three stages:

- **Raw Data:** Original files provided with the assignment.
- **Cleaned Data:** Valid records stored in `data/cleaned/`.
- **Rejected Data:** Invalid records stored in `data/cleaned/rejected/` for inspection and auditing.

### Cleaning Summary

| File | Cleaning Performed | Rejection Rules |
|---|---|---|
| `org_units.csv` | Standardized IDs and levels, trimmed spaces, removed exact duplicates. | Missing required fields, duplicate IDs, invalid parent references, self-parent relationships. |
| `people.csv` | Standardized user and organization IDs, formatted roles and locations. | Missing required fields, duplicate user IDs, invalid organization references. |
| `price_list.csv` | Standardized tool names and tiers, converted prices to numeric values. | Missing tool/tier, duplicate tool-tier combinations, negative prices. |
| `seats.csv` | Standardized IDs, validated licence dates and tool-tier combinations. | Invalid users, unknown tool tiers, missing grant dates, invalid dates. |
| `activity_events.csv` | Standardized IDs and event types, validated timestamps, removed exact duplicates. | Missing required fields, invalid timestamps, unknown users or tools. |

## 3. Important Data Quality Rules

- **Active licences:** A blank `revoked_on` means the seat is still held.
- **Unknown prices:** Missing prices remain blank; they are **not replaced with zero**.
- **Duplicate records:** Exact duplicates are removed where applicable.
- **Data integrity:** Invalid references and date inconsistencies are rejected.
- **Auditability:** Rejected records are saved separately instead of being silently discarded.

## 4. Output Files

- `data/cleaned/` — **Cleaned versions of all five CSV files** and `cleaning_report.csv`.
- `data/cleaned/rejected/` — Invalid records separated by source file.
- `cleaning_report.csv` — Reports **raw rows, cleaned rows, rejected rows, remaining duplicates, and missing cells**.

## 5. Test Design

Tests should validate **missing values, duplicate IDs, invalid references, date rules, blank revocation dates, unknown prices, and rejection counts**.

All tests must run **locally without network access**.
