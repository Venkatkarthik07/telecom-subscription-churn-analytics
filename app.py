"""Interactive Flask web dashboard and API for Telecom Subscription & Churn Analytics."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from flask import Flask, jsonify, render_template, request

from src.etl_cleaning import compute_summary_kpis, main as run_etl


PROJECT_ROOT = Path(__file__).resolve().parent
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telecom_cleaned.csv"


def load_telecom_data() -> pd.DataFrame:
    """Load cleaned telecom dataset, generating it automatically if absent."""
    if not CLEANED_DATA_PATH.exists():
        run_etl()
    return pd.read_csv(CLEANED_DATA_PATH)


def filter_subscribers(df: pd.DataFrame, params: dict[str, str]) -> pd.DataFrame:
    """Apply Power BI-style slicer filters to the subscriber DataFrame."""
    filtered = df
    filter_cols = {
        "segment": "customer_segment",
        "plan_tier": "plan_tier",
        "contract_type": "contract_type",
        "tenure_cohort": "tenure_cohort",
        "payment_method": "payment_method",
    }
    for param_key, col in filter_cols.items():
        val = params.get(param_key, "All")
        if val and val != "All":
            filtered = filtered[filtered[col] == val]
    return filtered


def create_app() -> Flask:
    """Application factory for the Telecom Churn Analytics web app."""
    app = Flask(__name__)
    base_df = load_telecom_data()

    slicer_options = {
        "segments": ["All"] + sorted(base_df["customer_segment"].dropna().unique().tolist()),
        "plan_tiers": ["All", "Basic", "Standard", "Pro", "Enterprise"],
        "contract_types": ["All"] + sorted(base_df["contract_type"].dropna().unique().tolist()),
        "tenure_cohorts": ["All", "0-6 Months", "7-12 Months", "13-24 Months", "25+ Months"],
        "payment_methods": ["All"] + sorted(base_df["payment_method"].dropna().unique().tolist()),
    }

    @app.get("/")
    def index() -> str:
        return render_template("index.html", slicers=slicer_options)

    @app.get("/api/kpis")
    def api_kpis() -> Any:
        filtered = filter_subscribers(base_df, request.args)
        kpis = compute_summary_kpis(filtered)

        if filtered.empty:
            return jsonify({"kpis": kpis, "cohorts": [], "plans": [], "high_risk_sample": []})

        cohorts = (
            filtered.groupby(["contract_type", "tenure_cohort"], as_index=False)
            .agg(
                subscribers=("customer_id", "count"),
                churned=("is_churned", "sum"),
                churn_rate_pct=("is_churned", lambda s: round(float(s.mean() * 100), 2)),
                avg_clv=("estimated_clv", lambda s: round(float(s.mean()), 2)),
            )
            .sort_values("churn_rate_pct", ascending=False)
        )

        plans = (
            filtered.groupby("plan_tier", as_index=False)
            .agg(
                subscribers=("customer_id", "count"),
                active_mrr=("monthly_charge", lambda s: round(float(s[filtered.loc[s.index, "is_churned"] == 0].sum()), 2)),
                avg_data_gb=("data_usage_gb", lambda s: round(float(s.mean()), 2)),
                churn_rate_pct=("is_churned", lambda s: round(float(s.mean() * 100), 2)),
            )
        )

        high_risk = (
            filtered[filtered["high_churn_risk_flag"] == 1]
            .sort_values(["support_tickets", "monthly_charge"], ascending=False)
            .head(15)[
                [
                    "customer_id",
                    "customer_segment",
                    "plan_tier",
                    "contract_type",
                    "contract_tenure_months",
                    "monthly_charge",
                    "support_tickets",
                    "is_churned",
                ]
            ]
        )

        return jsonify(
            {
                "kpis": kpis,
                "cohorts": cohorts.to_dict(orient="records"),
                "plans": plans.to_dict(orient="records"),
                "high_risk_sample": high_risk.to_dict(orient="records"),
            }
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5001, debug=False)
