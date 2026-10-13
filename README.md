# 🚀 AI Tool Adoption & Spend API

<p align="center">
  <strong>Understand AI adoption. Measure licence utilisation. Control spending.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/Pandas-Data%20Analytics-150458?logo=pandas" alt="Pandas">
  <img src="https://img.shields.io/badge/Pytest-Testing-0A9EDC?logo=pytest" alt="Pytest">
  <img src="https://img.shields.io/badge/Mode-Local%20Only-success" alt="Local only">
</p>

---

## 🎯 Project Overview

A **local-only FastAPI service** that analyses AI tool adoption, licence usage, and spending at **Helix Labs** using the five CSV exports supplied with the assignment.

The application provides REST API endpoints and a simple, single-page HTML interface where users can select a date range, optionally filter by organisation, and view analytical results.

## ✨ Key Features

| Feature | Description |
|---|---|
| 📊 Adoption Analytics | Measures licensed users, active users, and engagement percentage. |
| 💰 Spend Analytics | Calculates spending, idle spend, and cost per active user. |
| 🏢 Organisation Filtering | Includes the selected organisation and its descendants. |
| 🧹 Data Cleaning | Validates CSV records and generates cleaned data and rejected-record files. |
| 🌐 Web Interface | Enter dates and an organisation to retrieve results. |
| 🔌 REST API | Exposes summary and tool-level analytics. |
| 🧪 Offline Testing | Tests the service using local data and an in-process test client. |

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Data Processing:** Pandas
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Pytest, FastAPI TestClient

## 🏗️ Project Architecture

```text
             Supplied CSV Files
                     |
                     v
              Data Cleaning
              (clean_data.py)
                     |
                     v
              Cleaned CSV Data
                     |
                     v
             Analytics Engine
             (app/analytics.py)
                     |
                     v
              FastAPI Service
              (app/main.py)
                     |
             +-------+-------+
             |               |
             v               v
       HTML Interface     REST API
          ( / )       /api/summary
                      /api/tools
```

## 📂 Project Structure

```text
project/
├── app/
│   ├── main.py              # API and HTML interface
│   └── analytics.py         # Analytics calculations
├── data/
│   ├── raw/                 # Original CSV files
│   └── cleaned/
│       └── rejected/        # Rejected records
├── images/                  # Project screenshots and diagrams
│   ├── architecture.png     # System architecture
│   ├── web-interface.png    # HTML interface
│   ├── tool-details.png     # Tool analytics response
│   └── data-cleaning-output.png  # Data cleaning output
├── tests/                   # Automated tests and fixtures
├── clean_data.py            # Data cleaning pipeline
├── run.py                   # One-command launcher
├── requirements.txt         # Python dependencies
├── README.md
├── DATA.md
├── NOTES.md
└── AI.md
```



## ⚡ Installation & Execution

### One-command startup

From the project root, run:

```bash
python run.py
```

The launcher is designed to:

1. Create a project-local `.venv`.
2. Install the required dependencies.
3. Clean the supplied CSV files.
4. Start the FastAPI service on port `8000`.

**Keep the terminal open** while using the application.

### 🔄 Alternative Ways to Run

If you prefer to start the application manually, use one of the following methods.

#### Option 1: Run using the existing virtual environment

Use this option if `run.py` has already created `.venv` and installed the dependencies.

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Linux / macOS**

```bash
./.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### Option 2: Activate the virtual environment first

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Linux / macOS**

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Important:** These alternative commands assume your FastAPI application is located at `app/main.py` and exposes an application object named `app`. If your actual entry point is the root-level `main.py`, use `main:app` instead of `app.main:app`.

These commands start the server directly; they do not automatically run the data-cleaning pipeline. Run the cleaning step first if the required cleaned data does not exist.

**Recommended:** Use `python run.py` for the normal workflow.

## 🌐 Access the Application

Once the server starts, open the following URLs in your browser.

| Resource | URL |
|---|---|
| 🖥️ Web Interface | [http://127.0.0.1:8000/](http://127.0.0.1:8000/) |
| 📚 Interactive API Documentation | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| ❤️ Health Check | [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) |

## 🔌 API Endpoints

### 1. Health Check

```http
GET /health
```

Checks whether the service is running.

### 2. Adoption & Spend Summary

```http
GET /api/summary?from=2026-07-01&to=2026-07-31&org=ORG05
```

Returns overall adoption and spending metrics for the selected reporting period.

### 3. Tool-Level Details

```http
GET /api/tools?from=2026-07-01&to=2026-07-31&org=ORG05
```

Returns adoption, engagement, spending, idle spend, and cost-per-active-user metrics for tools **A through E in the required order**.

### Query Parameters

| Parameter | Required? | Description |
|---|---|---|
| `from` | Yes | Start date in `YYYY-MM-DD` format. |
| `to` | Yes | End date in `YYYY-MM-DD` format. |
| `org` | No | Organisation ID; includes the selected organisation and its descendants. |

### Error Handling

- **422 Unprocessable Entity:** Invalid dates or reversed date ranges.
- **404 Not Found:** Unknown organisation ID.

## 🧪 Run Tests

After the initial setup, stop the server using `Ctrl+C`.

From the project root, run:

```bash
python -m pytest -q
```

The automated tests use FastAPI's in-process test client and local fixture data. The test suite is designed to run without network access.

## 🔒 Data & Privacy

- Uses only the five CSV files supplied with the assignment.
- Processes data locally.
- Makes no external network or API calls at request time.
- Keeps rejected records available for inspection.
- Documents data sourcing, cleaning decisions, and test design in `DATA.md`.

## 🔮 Future Enhancements

- 📈 **Interactive dashboards:** Visualise adoption, engagement, and spending trends.
- 🤖 **Usage forecasting:** Predict future AI tool adoption using historical activity.
- 🎯 **Licence optimisation:** Identify underutilised licences and potential cost savings.
- 🚨 **Automated alerts:** Detect idle licences and unusual spending.
- 📊 **Historical analysis:** Compare spending and adoption across reporting periods.
- ☁️ **Cloud deployment:** Introduce database integration and production hosting.
- 🔐 **Access control:** Add authentication and role-based permissions.

*These are proposed enhancements, not features claimed to be implemented in the current version.*

## 📚 Additional Documentation

<details>
<summary><strong>📄 DATA.md — Data Sources & Testing</strong></summary>

Documents the five CSV sources, data-quality findings, cleaning rules, and test design.

</details>

<details>
<summary><strong>📝 NOTES.md — Decisions & Future Scope</strong></summary>

Explains implementation decisions, trade-offs, limitations, and future improvements.

</details>

<details>
<summary><strong>🤖 AI.md — AI Usage Disclosure</strong></summary>

Documents the AI tools used and how they assisted with development, review, and documentation.

</details>

---

<p align="center">
  <strong>⚡ Quick Start</strong>
  <br><br>
  Run <code>python run.py</code>
  <br>
  Open <a href="http://127.0.0.1:8000/">the web interface</a>
  <br>
  Run <code>python -m pytest -q</code> to verify the service.
</p>
