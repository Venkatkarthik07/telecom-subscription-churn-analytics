# Power BI Data Model & DAX Measures Guide

This guide documents the DAX measures, data model relationships, slicers, and drill-through visuals used in the **Telecom Subscription & Churn Analytics Dashboard**.

## 1. Data Source
Load `data/processed/telecom_cleaned.csv` (or connect directly to the MySQL views in `sql/schema_and_transformations.sql`) into Power BI Desktop as table `Subscribers`.

## 2. Core DAX Measures

```dax
Total Subscribers =
COUNTROWS(Subscribers)

Churned Subscribers =
CALCULATE(
    COUNTROWS(Subscribers),
    Subscribers[is_churned] = 1
)

Active Subscribers =
CALCULATE(
    COUNTROWS(Subscribers),
    Subscribers[is_churned] = 0
)

Churn Rate % =
DIVIDE([Churned Subscribers], [Total Subscribers], 0)

Retention Rate % =
1 - [Churn Rate %]

Monthly Recurring Revenue (MRR) =
CALCULATE(
    SUM(Subscribers[monthly_charge]),
    Subscribers[is_churned] = 0
)

MRR At Risk =
CALCULATE(
    SUM(Subscribers[monthly_charge]),
    Subscribers[is_churned] = 1
)

ARPU =
DIVIDE(
    SUM(Subscribers[monthly_charge]),
    [Total Subscribers],
    0
)

Avg Contract Tenure (Months) =
AVERAGE(Subscribers[contract_tenure_months])

Average CLV =
AVERAGE(Subscribers[estimated_clv])

Projected CLV =
DIVIDE([ARPU], MAX([Churn Rate %], 0.01), 0)
```

## 3. Recommended Dashboard Layout

### Page 1: Executive Overview
- **KPI Cards**: `Total Subscribers`, `Churn Rate %`, `Monthly Recurring Revenue (MRR)`, `ARPU`, `Avg Contract Tenure (Months)`, `Average CLV`.
- **Slicers**: `customer_segment`, `plan_tier`, `contract_type`, `tenure_cohort`, `payment_method`.
- **Visuals**:
  - Clustered Bar Chart: `Churn Rate %` by `contract_type` and `plan_tier`
  - Donut Chart: `MRR` share by `customer_segment`
  - Line & Column Chart: `Active Subscribers` vs `Churn Rate %` across `tenure_cohort`

### Page 2: High-Churn Cohort Drill-Through
- Configure **Drill-Through** on `contract_type` and `tenure_cohort`.
- Scatter Plot: `data_usage_gb` vs `support_tickets` colored by `is_churned`.
- Matrix Table: `plan_tier` x `tenure_cohort` showing `Total Subscribers`, `Churn Rate %`, `MRR At Risk`, and `Average CLV`.
- Actionable Retention Filter: Highlight cohorts with `Churn Rate % > 25%` and `support_tickets >= 3` for targeted retention outreach.
