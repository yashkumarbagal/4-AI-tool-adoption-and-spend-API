# 📝 Project Notes

## 🎯 Project Overview

Built a **local-only FastAPI service** to analyse AI tool adoption, licence utilisation, and spending at Helix Labs using the five CSV files supplied with the assignment.

## 🧠 Key Decisions

- ⚙️ **Rule-based analytics:** Used Python and Pandas to calculate the required metrics without an unnecessary ML model.
- 🧹 **Data cleaning:** `app/cleaning.py` cleans data in memory, while `clean_data.py` generates cleaned files and a quality report.
- 💰 **Missing prices:** Missing prices are not automatically replaced with zero.
- 📅 **Date handling:** Blank `revoked_on` dates remain missing.
- 🔍 **Data validation:** Standardises identifiers, validates dates and references, and removes duplicates where implemented.
- 🌐 **Offline service:** Uses local CSV files without external API calls.
- 🧪 **Testing:** Used Pytest to verify API behaviour and analytical logic.

## 🏗️ System Architecture

The architecture shows the complete workflow, from raw CSV files through data cleaning and API processing to the browser interface and automated testing.

![AI Tool Adoption and Spend API Architecture](images/architecture.png)

**Main components:**

1. 📂 Raw CSV data
2. 🧹 Pandas data-cleaning pipeline
3. 📊 Cleaned data, rejected records, and quality report
4. ⚡ FastAPI service and endpoints
5. 🌐 HTML interface
6. 🧪 Offline testing with Pytest

## 🖥️ Implementation Evidence

### 1. Web Interface

Users can select a date range, optionally enter an organisation ID, and retrieve adoption and spending results.

![AI Tool Adoption and Spend Web Interface](images/web-interface.png)

### 2. Tool-Level Analytics

The tool-details endpoint returns licensed users, active users, engagement percentage, spending, idle spend, and cost per active user.

![Tool-Level Analytics Response](images/tool-details.png)

### 3. Data Cleaning Output

The cleaning pipeline generates cleaned CSV files, rejected records, and a quality report.

![Data Cleaning Terminal Output](images/data-cleaning-output.png)

## ✂️ What Was Left Out

- Authentication and role-based access control.
- Database integration and cloud deployment.
- Advanced dashboards and downloadable reports.
- Machine learning and predictive analytics.

These features were excluded to keep the implementation focused on the assignment requirements.

## ⚠️ Known Limitations

- Results depend on the quality and completeness of the supplied CSV files.
- Missing prices can limit spending analysis.
- Current analytics use defined business rules rather than a trained ML model.
- The service is designed for local evaluation rather than production-scale deployment.
-  Duplicate rows removed during cleaning are not necessarily counted as rejected records.

## 🔮 Future Scope

- 🧪 **Improved testing:** Add tests for revoked and re-granted licence periods and replacement CSV files.
- 💰 **Accurate spending:** Verify spending calculations and currency rounding.
- 📊 **Interactive dashboards:** Visualise adoption and spending trends.
- 🤖 **Usage forecasting:** Predict future AI-tool usage using historical activity data.
- 🎯 **Licence optimisation:** Identify underused licences and potential cost savings.
- 🚨 **Automated alerts:** Detect idle licences and unusual spending.
- 🔐 **Authentication:** Add secure access and role-based permissions.
- ☁️ **Scalability:** Integrate a database and support cloud deployment.

## ✅ Next Steps

- Strengthen automated test coverage.
- Reconcile data-cleaning counts and rejected records.
- Improve reporting and visualisation.
- Evaluate predictive analytics as a future enhancement.
