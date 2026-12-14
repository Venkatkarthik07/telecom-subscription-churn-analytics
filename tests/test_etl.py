"""Unit tests for telecom data cleaning, plan tier standardization, and KPI calculation."""

from __future__ import annotations

import unittest
import pandas as pd

from data.generate_raw_data import generate_raw_telecom_data
from src.etl_cleaning import clean_telecom_dataset, compute_summary_kpis, standardize_plan_tier


class TestTelecomETL(unittest.TestCase):
    def test_standardize_plan_tier_variants(self) -> None:
        self.assertEqual(standardize_plan_tier("basic "), "Basic")
        self.assertEqual(standardize_plan_tier("pro-tier"), "Pro")
        self.assertEqual(standardize_plan_tier("TIER4"), "Enterprise")
        self.assertEqual(standardize_plan_tier("std"), "Standard")

    def test_clean_telecom_dataset_removes_duplicates_and_nulls(self) -> None:
        raw_df = generate_raw_telecom_data(n_rows=120, seed=7)
        clean_df = clean_telecom_dataset(raw_df)

        self.assertEqual(len(clean_df), 120)
        self.assertEqual(clean_df["customer_id"].nunique(), 120)
        self.assertFalse(clean_df[["monthly_charge", "data_usage_gb", "voice_minutes", "contract_tenure_months"]].isna().any().any())
        self.assertTrue(set(clean_df["plan_tier"].unique()).issubset({"Basic", "Standard", "Pro", "Enterprise"}))

    def test_compute_summary_kpis_values(self) -> None:
        sample = pd.DataFrame(
            {
                "customer_id": ["TEL-1", "TEL-2"],
                "monthly_charge": [50.0, 100.0],
                "contract_tenure_months": [10, 20],
                "is_churned": [1, 0],
                "estimated_clv": [500.0, 2000.0],
            }
        )
        kpis = compute_summary_kpis(sample)
        self.assertEqual(kpis["total_subscribers"], 2)
        self.assertEqual(kpis["churn_rate_pct"], 50.0)
        self.assertEqual(kpis["monthly_recurring_revenue"], 100.0)
        self.assertEqual(kpis["arpu"], 75.0)
        self.assertEqual(kpis["avg_contract_tenure_months"], 15.0)
        self.assertEqual(kpis["avg_clv"], 1250.0)


if __name__ == "__main__":
    unittest.main()
