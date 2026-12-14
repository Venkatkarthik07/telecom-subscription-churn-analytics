"""Generate realistic raw telecom billing and usage datasets with intentional data quality issues."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


RAW_PLAN_VARIANTS = {
    "Basic": ["Basic", "basic ", "BASIC", "basic plan", "starter", "tier1"],
    "Standard": ["Standard", "std", "STANDARD", "plus", "tier2"],
    "Pro": ["Pro", "pro-tier", "PRO", "professional", "tier3"],
    "Enterprise": ["Enterprise", "ent", "ENTERPRISE", "business", "tier4"],
}

SEGMENT_VARIANTS = {
    "Consumer": ["Consumer", "consumer", "Retail", "B2C"],
    "SMB": ["SMB", "smb", "Small Business"],
    "Enterprise": ["Enterprise", "Corporate", "B2B"],
}

PLAN_PRICE_MAP = {
    "Basic": 29.99,
    "Standard": 49.99,
    "Pro": 79.99,
    "Enterprise": 149.99,
}


def generate_raw_telecom_data(n_rows: int = 2500, seed: int = 42) -> pd.DataFrame:
    """Create a synthetic raw telecom billing and usage DataFrame."""
    rng = np.random.default_rng(seed)

    segments = rng.choice(["Consumer", "SMB", "Enterprise"], size=n_rows, p=[0.65, 0.25, 0.10])
    canonical_plans = []
    for seg in segments:
        if seg == "Consumer":
            canonical_plans.append(rng.choice(["Basic", "Standard", "Pro"], p=[0.45, 0.40, 0.15]))
        elif seg == "SMB":
            canonical_plans.append(rng.choice(["Standard", "Pro", "Enterprise"], p=[0.35, 0.45, 0.20]))
        else:
            canonical_plans.append(rng.choice(["Pro", "Enterprise"], p=[0.25, 0.75]))

    contract_types = rng.choice(["Month-to-Month", "One Year", "Two Year"], size=n_rows, p=[0.52, 0.28, 0.20])
    tenure_months = np.where(
        contract_types == "Month-to-Month",
        rng.integers(1, 24, size=n_rows),
        np.where(contract_types == "One Year", rng.integers(6, 36, size=n_rows), rng.integers(12, 60, size=n_rows)),
    )

    monthly_charges = np.array([PLAN_PRICE_MAP[p] for p in canonical_plans], dtype=float)
    monthly_charges += rng.normal(0.0, 4.5, size=n_rows)
    monthly_charges = np.round(np.clip(monthly_charges, 19.99, 249.99), 2)

    base_gb = {"Basic": 15.0, "Standard": 45.0, "Pro": 110.0, "Enterprise": 280.0}
    data_usage_gb = np.round(
        np.clip([base_gb[p] + rng.normal(0, base_gb[p] * 0.3) for p in canonical_plans], 1.0, 600.0),
        2,
    )
    voice_minutes = rng.integers(50, 1800, size=n_rows)
    support_tickets = rng.poisson(1.4, size=n_rows)
    payment_methods = rng.choice(
        ["Electronic Check", "Credit Card", "Bank Transfer", "Auto-Pay"],
        size=n_rows,
        p=[0.34, 0.26, 0.20, 0.20],
    )

    # Realistic churn probability driven by month-to-month contracts, high tickets, low tenure
    churn_logit = (
        -1.9
        + np.where(contract_types == "Month-to-Month", 1.35, 0.0)
        + np.where(contract_types == "One Year", 0.35, 0.0)
        + np.where(tenure_months <= 6, 0.95, 0.0)
        + 0.28 * np.clip(support_tickets - 1, 0, 6)
        + np.where(payment_methods == "Electronic Check", 0.35, 0.0)
    )
    churn_prob = 1.0 / (1.0 + np.exp(-churn_logit))
    is_churned = rng.binomial(1, churn_prob)

    end_date = pd.Timestamp("2026-11-30")
    signup_dates = [end_date - pd.DateOffset(months=int(t)) for t in tenure_months]
    churn_dates = [
        (s + pd.DateOffset(months=int(rng.integers(1, max(2, int(t) + 1))))).strftime("%Y-%m-%d") if c == 1 else None
        for s, t, c in zip(signup_dates, tenure_months, is_churned)
    ]

    df = pd.DataFrame(
        {
            "customer_id": [f"TEL-{10000 + i}" for i in range(n_rows)],
            "signup_date": [d.strftime("%Y-%m-%d") for d in signup_dates],
            "segment": [rng.choice(SEGMENT_VARIANTS[s]) for s in segments],
            "plan_tier_raw": [rng.choice(RAW_PLAN_VARIANTS[p]) for p in canonical_plans],
            "contract_type": contract_types,
            "contract_tenure_months": tenure_months.astype(float),
            "monthly_charge": monthly_charges,
            "data_usage_gb": data_usage_gb,
            "voice_minutes": voice_minutes.astype(float),
            "support_tickets": support_tickets.astype(float),
            "payment_method": payment_methods,
            "churned": np.where(is_churned == 1, "Yes", "No"),
            "churn_date": churn_dates,
        }
    )

    # Inject missing records & duplicate rows to mirror raw telecom exports
    for col, frac in [
        ("monthly_charge", 0.03),
        ("data_usage_gb", 0.04),
        ("voice_minutes", 0.025),
        ("contract_tenure_months", 0.02),
        ("payment_method", 0.02),
    ]:
        missing_idx = rng.choice(n_rows, size=int(n_rows * frac), replace=False)
        df.loc[missing_idx, col] = np.nan

    duplicates = df.sample(n=25, random_state=seed)
    df = pd.concat([df, duplicates], ignore_index=True)
    return df


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_dir = project_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_path = raw_dir / "telecom_billing_usage_raw.csv"
    df = generate_raw_telecom_data()
    df.to_csv(output_path, index=False)
    print(f"Generated raw telecom dataset: {output_path} ({len(df)} rows)")


if __name__ == "__main__":
    main()
