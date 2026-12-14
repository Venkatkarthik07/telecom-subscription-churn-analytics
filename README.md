# Telecom Subscription & Churn Analytics Dashboard

An end-to-end telecom customer retention, billing analytics, and churn cohort intelligence project built with **Python (Pandas, NumPy)**, **MySQL**, **Excel**, and **Power BI**.

## Overview
This project monitors subscriber retention, Monthly Recurring Revenue (MRR), service usage trends, and high-churn contract cohorts across customer segments (`Consumer`, `SMB`, `Enterprise`).

### Key Capabilities
- **Data Cleaning & Standardization**: Handles missing billing/usage records, deduplicates subscriber IDs, and standardizes inconsistent plan tier labels (`Basic`, `Standard`, `Pro`, `Enterprise`) in both Python and SQL.
- **KPI Engineering**: Computes **Churn Rate**, **Retention Rate**, **Monthly Recurring Revenue (MRR)**, **Average Revenue Per User (ARPU)**, **Contract Tenure**, and **Customer Lifetime Value (CLV)**.
- **Cohort & Segment Analytics**: Isolates high-churn contract cohorts (e.g., Month-to-Month `0-6 Months` with elevated support tickets) to support targeted retention campaigns.
- **Power BI & Reporting**: Includes MySQL analytical views, documented DAX measures, Excel KPI workbook export, and a standalone interactive HTML dashboard preview.

## Tech Stack
- **Languages & Libraries**: Python, Pandas, NumPy, SQL
- **Database**: MySQL (`sql/schema_and_transformations.sql`)
- **BI & Reporting**: Power BI (DAX measures & slicer design), Excel (`openpyxl`), HTML Dashboard

## Project Structure
```text
telecom-subscription-churn-analytics/
├── data/
│   ├── generate_raw_data.py        # Generates raw telecom billing/usage CSV with realistic anomalies
│   ├── raw/                        # Raw staging CSV
│   └── processed/                  # Cleaned dataset ready for Power BI / Excel
├── powerbi/
│   └── DAX_Measures.md             # DAX formulas, slicers, and drill-through dashboard layout
├── reports/
│   └── telecom_dashboard.html      # Interactive HTML KPI & cohort preview
├── sql/
│   └── schema_and_transformations.sql  # MySQL DDL, cleaning SQL, and analytical views
├── src/
│   ├── etl_cleaning.py             # Pandas/NumPy cleaning, standardization, KPI & Excel export
│   └── kpi_analysis.py             # Cohort summary & HTML dashboard generator
├── tests/
│   └── test_etl.py                 # Unit tests for ETL and KPI calculations
└── requirements.txt
```

## Quick Start

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Generate raw data, run ETL cleaning, and build the KPI dashboard**
   ```bash
   python -m data.generate_raw_data
   python -m src.etl_cleaning
   python -m src.kpi_analysis
   ```

3. **Run unit tests**
   ```bash
   python -m unittest discover -s tests -v
   ```

4. **MySQL & Power BI Setup**
   - Execute `sql/schema_and_transformations.sql` in MySQL to create staging/cleaned tables and analytical views (`v_executive_kpis`, `v_churn_by_contract_cohort`, `v_segment_usage_trends`).
   - Connect Power BI Desktop to `data/processed/telecom_cleaned.csv` or the MySQL views and add the DAX measures documented in `powerbi/DAX_Measures.md`.
