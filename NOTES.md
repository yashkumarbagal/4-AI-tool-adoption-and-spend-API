# 📝 Project Notes

## 🎯 Project Overview

Built a **local-only FastAPI service** to analyse AI tool adoption, licence utilisation, and spending at Helix Labs using the five CSV files supplied with the assignment.

## ⚙️ Key Decisions

- 🧹 **Data cleaning:** Used Python and Pandas to standardise values and validate records.
- 🔍 **Data quality:** Saved cleaned files, rejected records, and a cleaning report separately.
- 💰 **Missing prices:** Kept unknown prices missing instead of treating them as zero.
- 👥 **Licence status:** Treated a blank `revoked_on` as a licence that is still held.
- ⚡ **API design:** Implemented summary and tool-level endpoints with date-range and optional organisation filtering.
- 🌐 **User interface:** Built a simple HTML interface served by FastAPI.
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

## 🔮 Future Scope

- 📊 **Interactive dashboards** for adoption and spending trends.
- 🤖 **Usage forecasting** using historical activity data.
- 🎯 **Licence optimisation** to identify underused licences and potential savings.
- 🚨 **Automated alerts** for idle licences and unusual spending.
- 🔐 **Authentication** and role-based access.
- ☁️ **Database integration** and cloud deployment.

## ✅ Next Steps

- Strengthen automated test coverage.
- Reconcile data-cleaning counts and rejected records.
- Improve reporting and visualisation.
- Evaluate predictive analytics as a future enhancement.
