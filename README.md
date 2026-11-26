
# BANKWISE
### Banking Data Engineering, Machine Learning & Analytics Platform

BANKWISE is an end-to-end banking data platform that integrates data engineering, machine learning, and business intelligence to automate data processing and generate actionable insights across three banking datasets.

## Project Overview

BANKWISE brings together automated data ingestion, data quality validation, machine learning predictions, ETL processing, data warehousing, and interactive analytics.

### Supported Datasets

| Dataset | Main Objective |
|---|---|
| Bank Marketing | Customer segmentation and campaign performance analysis |
| Credit Card Fraud | Fraudulent transaction detection |
| PaySim | Financial transaction analysis and suspicious activity detection |

## Architecture

The platform follows a structured data processing workflow:

1. **Ingestion** – Detect and receive incoming CSV files.
2. **Validation** – Check data structure and quality.
3. **Bronze Layer** – Store raw and intermediate datasets.
4. **Silver Layer** – Clean, prepare, and merge validated records.
5. **Machine Learning** – Generate predictions using trained models.
6. **Gold Layer** – Build analytical datasets and aggregated metrics.
7. **PostgreSQL** – Store processed data and analytical results.
8. **Visualization** – Present insights through Streamlit and Power BI Desktop.

## Key Features

- Automated incoming CSV file monitoring.
- Data validation and quality checks.
- Bronze, Silver, and Gold data processing layers.
- Machine learning prediction pipelines for three datasets.
- Idempotent Silver data merging.
- PostgreSQL data warehouse integration.
- Gold refresh queue with retry handling.
- Interactive Streamlit analytics dashboard.
- Automatic Streamlit dashboard refresh.
- Power BI Desktop refresh integration through Power Automate Desktop.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn, XGBoost, Imbalanced-learn |
| Data Warehouse | PostgreSQL |
| Database Connectivity | SQLAlchemy, Psycopg2 |
| Dashboard | Streamlit |
| Business Intelligence | Microsoft Power BI Desktop |
| Automation | Python Watcher, Windows Task Scheduler, Power Automate Desktop |
| Version Control | Git, Git LFS |

## Project Structure

```text
BANKWISE/
├── dashboards/
│   └── streamlit/
│       ├── app.py
│       ├── services/
│       └── utils/
├── data/
│   ├── raw/
│   ├── bronze/
│   ├── silver/
│   ├── gold/
│   ├── incoming/
│   ├── processed/
│   └── rejected/
├── models/
├── reports/
├── src/
│   ├── ingestion/
│   ├── validation/
│   ├── transformation/
│   └── ml/
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd BANKWISE
```

### 2. Download Machine Learning Models

Git LFS is required to retrieve the model artifacts.

```bash
git lfs install
git lfs pull
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create your local environment file:

```powershell
Copy-Item dashboards/streamlit/.env.example dashboards/streamlit/.env
```

Configure the PostgreSQL connection in `dashboards/streamlit/.env`:

```env
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=bankwise_dw
DB_USER=your_database_user
DB_PASSWORD=your_database_password
```

A PostgreSQL database with the required BANKWISE schemas and tables must be available before running the application.

## Running the Application

### Streamlit Dashboard

From the project root:

```powershell
cd dashboards/streamlit
streamlit run app.py
```

The dashboard provides three analytical modules:

- Bank Marketing Analytics
- Credit Card Fraud Analytics
- PaySim Analytics

### Automated Incoming Data Watcher

Run this command from the project root:

```powershell
python -m src.ingestion.watcher_service
```

The watcher monitors incoming dataset folders and processes newly detected files.

Expected incoming folders:

```text
data/incoming/
├── bank_marketing/
├── creditcard/
└── paysim/
```

The automated workflow handles validation, prediction, Silver merging, Gold refresh processing, and configured downstream dashboard refresh operations.

## Power BI Integration

BANKWISE supports integration with Microsoft Power BI Desktop.

The automation workflow can trigger a configured Power Automate Desktop flow named:

`BANKWISE_POWERBI_REFRESH`

Power BI Desktop and the corresponding local automation flow must be configured on the Windows machine.

**Note:** The Power BI `.pbix` report file is not included in this repository.

## Security

- Database credentials are stored in local environment variables.
- The real `.env` file is excluded from version control.
- `.env.example` provides the required configuration template.
- Large datasets and temporary files are excluded from Git.
- Machine learning model artifacts are managed through Git LFS.

## Important Notes

- Raw datasets are not included in this repository.
- PostgreSQL database initialization scripts are not currently provided.
- Configure the database and required schemas before starting the pipelines.
- Power BI Desktop integration requires local Windows configuration.

## Project Goals

BANKWISE demonstrates the integration of:

- Data Engineering
- Machine Learning
- Data Quality and Validation
- ETL Automation
- Data Warehousing
- Business Intelligence
- Operational Automation

---

**BANKWISE — Turning Banking Data into Actionable Insights.**
