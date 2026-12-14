# Telecom Subscription & Churn Analytics Dashboard

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Cleaning-150458?logo=pandas&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-KPI%20Views-4479A1?logo=mysql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi&logoColor=black)

A telecom analytics project built to track subscriber retention, monthly recurring revenue (MRR), service usage, and high-churn customer cohorts across Consumer, SMB, and Enterprise segments.

## Problem Statement
Raw telecom billing and usage exports often contain duplicate subscriber IDs, missing usage/charge fields, and inconsistent plan labels (such as `basic `, `starter`, `pro-tier`, and `tier4`). This project standardizes the raw data in Python and SQL, computes core retention KPIs, and structures the output for Power BI slicers and cohort drill-through analysis.

## Key Metrics Observed (Sample Run — 2,500 Subscribers)

| KPI | Value |
| :--- | ---: |
| Total Subscribers | 2,500 |
| Active Subscribers | 1,603 |
| Churned Subscribers | 897 |
| Churn Rate | 35.88% |
| Retention Rate | 64.12% |
| Active Monthly Recurring Revenue (MRR) | $100,791.08 |
| Average Revenue Per User (ARPU) | $63.50 |
| Average Contract Tenure | 18.72 months |
| Average Customer Lifetime Value (CLV) | $1,185.65 |

## Tech Stack
- **Data Cleaning & KPI Engineering**: Python, Pandas, NumPy
- **Web Interface**: Flask, HTML, CSS, JavaScript (`app.py`)
- **Database & SQL Views**: MySQL (`sql/schema_and_transformations.sql`)
- **Reporting & BI**: Power BI (`powerbi/DAX_Measures.md`), Excel (`openpyxl`), HTML Dashboard (`reports/telecom_dashboard.html`)

## Repository Layout
- `app.py` — interactive Flask dashboard (`http://127.0.0.1:5001`) with live segment, plan tier, contract, tenure cohort, and payment slicers
- `data/generate_raw_data.py` — creates sample raw billing/usage CSV (`2,525` rows with missing fields and duplicates)
- `src/etl_cleaning.py` — deduplicates records, normalizes plan tiers (`Basic`, `Standard`, `Pro`, `Enterprise`), imputes missing values by tier median, computes KPIs, and exports cleaned CSV + Excel workbook
- `src/kpi_analysis.py` — builds the standalone HTML KPI and cohort summary dashboard
- `sql/schema_and_transformations.sql` — MySQL staging/cleaned tables and views (`v_executive_kpis`, `v_churn_by_contract_cohort`, `v_segment_usage_trends`)
- `powerbi/DAX_Measures.md` — DAX measures and slicer/drill-through setup notes for Power BI Desktop
- `tests/test_etl.py` — unit tests covering plan-tier mapping, deduplication, imputation, and KPI calculations

## Running Locally
```bash
pip install -r requirements.txt
python -m data.generate_raw_data
python -m src.etl_cleaning
python -m src.kpi_analysis
python -m unittest discover -s tests -v
python app.py
```

Open `http://127.0.0.1:5001` in your browser for the interactive web dashboard (with live slicers), open `reports/telecom_dashboard.html` for the static snapshot, or load `data/processed/telecom_cleaned.csv` into Power BI Desktop using the measures in `powerbi/DAX_Measures.md`.

## Author
**Kasamsetty Venkata Karthik** — [GitHub](https://github.com/Venkatkarthik07) · venkatakarthik.6304@gmail.com
