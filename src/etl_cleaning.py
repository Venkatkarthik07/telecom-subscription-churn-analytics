"""Clean and transform raw telecom billing and usage data into Power BI / Excel-ready datasets."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


PLAN_TIER_MAPPING = {
    "basic": "Basic",
    "basic plan": "Basic",
    "starter": "Basic",
    "tier1": "Basic",
    "standard": "Standard",
    "std": "Standard",
    "plus": "Standard",
    "tier2": "Standard",
    "pro": "Pro",
    "pro-tier": "Pro",
    "professional": "Pro",
    "tier3": "Pro",
    "enterprise": "Enterprise",
    "ent": "Enterprise",
    "business": "Enterprise",
    "tier4": "Enterprise",
}

SEGMENT_MAPPING = {
    "consumer": "Consumer",
    "retail": "Consumer",
    "b2c": "Consumer",
    "smb": "SMB",
    "small business": "SMB",
    "enterprise": "Enterprise",
    "corporate": "Enterprise",
    "b2b": "Enterprise",
}


def standardize_plan_tier(value: object) -> str:
    """Map raw plan tier strings into canonical tiers: Basic, Standard, Pro, Enterprise."""
    if pd.isna(value):
        return "Basic"
    normalized = str(value).strip().lower()
    return PLAN_TIER_MAPPING.get(normalized, "Basic")


def standardize_segment(value: object) -> str:
    """Normalize customer segment labels."""
    if pd.isna(value):
        return "Consumer"
    normalized = str(value).strip().lower()
    return SEGMENT_MAPPING.get(normalized, "Consumer")


def assign_tenure_cohort(months: float | int) -> str:
    """Bucket contract tenure in months into cohort bands for Power BI slicers."""
    if months <= 6:
        return "0-6 Months"
    if months <= 12:
        return "7-12 Months"
    if months <= 24:
        return "13-24 Months"
    return "25+ Months"


def clean_telecom_dataset(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Deduplicate, standardize plan tiers/segments, impute missing values, and derive KPI fields."""
    df = raw_df.copy()

    # 1. Deduplicate by customer_id
    df["customer_id"] = df["customer_id"].astype(str).str.strip()
    df = df.drop_duplicates(subset=["customer_id"], keep="first").reset_index(drop=True)

    # 2. Standardize categorical fields
    df["customer_segment"] = df["segment"].apply(standardize_segment)
    df["plan_tier"] = df["plan_tier_raw"].apply(standardize_plan_tier)
    df["payment_method"] = df["payment_method"].fillna("Electronic Check").astype(str).str.strip()
    df["contract_type"] = df["contract_type"].fillna("Month-to-Month").astype(str).str.strip()

    # 3. Impute missing numeric billing and usage fields using plan-tier medians
    df["contract_tenure_months"] = (
        df.groupby("contract_type")["contract_tenure_months"]
        .transform(lambda s: s.fillna(s.median()))
        .round()
        .clip(lower=1)
        .astype(int)
    )
    for col in ("monthly_charge", "data_usage_gb", "voice_minutes"):
        df[col] = df.groupby("plan_tier")[col].transform(lambda s: s.fillna(s.median()))
        df[col] = df[col].fillna(df[col].median())

    df["monthly_charge"] = df["monthly_charge"].round(2)
    df["data_usage_gb"] = df["data_usage_gb"].round(2)
    df["voice_minutes"] = df["voice_minutes"].round().astype(int)
    df["support_tickets"] = df["support_tickets"].fillna(0).astype(int)

    # 4. Binary churn flag and KPI columns
    df["is_churned"] = df["churned"].astype(str).str.strip().str.lower().isin({"yes", "1", "true", "y"}).astype(int)
    df["tenure_cohort"] = df["contract_tenure_months"].apply(assign_tenure_cohort)
    df["estimated_clv"] = np.round(df["monthly_charge"] * df["contract_tenure_months"], 2)
    df["high_churn_risk_flag"] = np.where(
        (df["contract_type"] == "Month-to-Month") & ((df["contract_tenure_months"] <= 6) | (df["support_tickets"] >= 3)),
        1,
        0,
    )

    ordered_cols = [
        "customer_id",
        "signup_date",
        "customer_segment",
        "plan_tier",
        "contract_type",
        "contract_tenure_months",
        "tenure_cohort",
        "monthly_charge",
        "data_usage_gb",
        "voice_minutes",
        "support_tickets",
        "payment_method",
        "is_churned",
        "churn_date",
        "estimated_clv",
        "high_churn_risk_flag",
    ]
    return df[ordered_cols]


def compute_summary_kpis(clean_df: pd.DataFrame) -> dict[str, float | int]:
    """Calculate core telecom KPIs: Churn Rate, ARPU, MRR, Avg Contract Tenure, and Average CLV."""
    total_subscribers = int(len(clean_df))
    churned_subscribers = int(clean_df["is_churned"].sum())
    active_subscribers = total_subscribers - churned_subscribers
    churn_rate_pct = round((churned_subscribers / total_subscribers) * 100, 2) if total_subscribers else 0.0
    mrr = round(float(clean_df.loc[clean_df["is_churned"] == 0, "monthly_charge"].sum()), 2)
    arpu = round(float(clean_df["monthly_charge"].mean()), 2) if total_subscribers else 0.0
    avg_tenure = round(float(clean_df["contract_tenure_months"].mean()), 2) if total_subscribers else 0.0
    avg_clv = round(float(clean_df["estimated_clv"].mean()), 2) if total_subscribers else 0.0

    return {
        "total_subscribers": total_subscribers,
        "active_subscribers": active_subscribers,
        "churned_subscribers": churned_subscribers,
        "churn_rate_pct": churn_rate_pct,
        "retention_rate_pct": round(100.0 - churn_rate_pct, 2),
        "monthly_recurring_revenue": mrr,
        "arpu": arpu,
        "avg_contract_tenure_months": avg_tenure,
        "avg_clv": avg_clv,
    }


def export_excel_report(clean_df: pd.DataFrame, output_xlsx: Path) -> bool:
    """Export KPI summary, cohort churn, segment breakdown, and cleaned records to Excel."""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return False

    kpis = compute_summary_kpis(clean_df)
    kpi_df = pd.DataFrame(list(kpis.items()), columns=["KPI", "Value"])
    cohort_df = (
        clean_df.groupby(["contract_type", "tenure_cohort"], as_index=False)
        .agg(
            subscribers=("customer_id", "count"),
            churned=("is_churned", "sum"),
            churn_rate_pct=("is_churned", lambda s: round(s.mean() * 100, 2)),
            arpu=("monthly_charge", lambda s: round(s.mean(), 2)),
            avg_clv=("estimated_clv", lambda s: round(s.mean(), 2)),
        )
        .sort_values("churn_rate_pct", ascending=False)
    )
    segment_df = (
        clean_df.groupby(["customer_segment", "plan_tier"], as_index=False)
        .agg(
            subscribers=("customer_id", "count"),
            active_mrr=("monthly_charge", lambda s: round(s[clean_df.loc[s.index, "is_churned"] == 0].sum(), 2)),
            avg_data_gb=("data_usage_gb", lambda s: round(s.mean(), 2)),
            churn_rate_pct=("is_churned", lambda s: round(s.mean() * 100, 2)),
        )
    )

    output_xlsx.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_xlsx, engine="openpyxl") as writer:
        kpi_df.to_excel(writer, sheet_name="Executive_KPIs", index=False)
        cohort_df.to_excel(writer, sheet_name="Cohort_Churn", index=False)
        segment_df.to_excel(writer, sheet_name="Segment_Usage_MRR", index=False)
        clean_df.to_excel(writer, sheet_name="Cleaned_Subscribers", index=False)
    return True


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_path = project_root / "data" / "raw" / "telecom_billing_usage_raw.csv"
    if not raw_path.exists():
        from data.generate_raw_data import generate_raw_telecom_data

        raw_path.parent.mkdir(parents=True, exist_ok=True)
        generate_raw_telecom_data().to_csv(raw_path, index=False)

    raw_df = pd.read_csv(raw_path)
    clean_df = clean_telecom_dataset(raw_df)

    processed_path = project_root / "data" / "processed" / "telecom_cleaned.csv"
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(processed_path, index=False)

    kpis = compute_summary_kpis(clean_df)
    print("Cleaned dataset saved:", processed_path)
    for k, v in kpis.items():
        print(f"  {k}: {v}")

    xlsx_path = project_root / "reports" / "telecom_churn_kpi_report.xlsx"
    if export_excel_report(clean_df, xlsx_path):
        print("Excel KPI workbook saved:", xlsx_path)
    else:
        print("openpyxl not installed; skipped .xlsx export (CSV outputs generated).")


if __name__ == "__main__":
    main()
