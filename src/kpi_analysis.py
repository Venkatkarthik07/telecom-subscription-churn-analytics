"""Generate cohort retention analysis and a standalone interactive HTML dashboard."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from src.etl_cleaning import compute_summary_kpis


def build_html_dashboard(clean_df: pd.DataFrame, output_html: Path) -> None:
    """Create a self-contained interactive HTML report mirroring the Power BI dashboard views."""
    kpis = compute_summary_kpis(clean_df)

    cohort_summary = (
        clean_df.groupby(["contract_type", "tenure_cohort"], as_index=False)
        .agg(
            subscribers=("customer_id", "count"),
            churned=("is_churned", "sum"),
            churn_rate_pct=("is_churned", lambda s: round(s.mean() * 100, 2)),
            avg_clv=("estimated_clv", lambda s: round(s.mean(), 2)),
        )
        .sort_values("churn_rate_pct", ascending=False)
    )

    segment_summary = (
        clean_df.groupby(["customer_segment", "plan_tier"], as_index=False)
        .agg(
            subscribers=("customer_id", "count"),
            mrr=("monthly_charge", lambda s: round(s[clean_df.loc[s.index, "is_churned"] == 0].sum(), 2)),
            arpu=("monthly_charge", lambda s: round(s.mean(), 2)),
            avg_data_gb=("data_usage_gb", lambda s: round(s.mean(), 2)),
            churn_rate_pct=("is_churned", lambda s: round(s.mean() * 100, 2)),
        )
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Telecom Subscription &amp; Churn Analytics Dashboard</title>
  <style>
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
    .container {{ max-width: 1180px; margin: 0 auto; }}
    h1 {{ margin-bottom: 6px; font-size: 1.8rem; color: #f8fafc; }}
    .subtitle {{ color: #94a3b8; margin-bottom: 24px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 28px; }}
    .kpi-card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; }}
    .kpi-label {{ font-size: 0.8rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-value {{ font-size: 1.65rem; font-weight: 700; margin-top: 6px; color: #38bdf8; }}
    .panel {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 20px; margin-bottom: 24px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 0.92rem; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    .badge-high {{ background: rgba(239, 68, 68, 0.2); color: #fca5a5; padding: 2px 8px; border-radius: 999px; font-size: 0.8rem; }}
    .badge-ok {{ background: rgba(34, 197, 94, 0.2); color: #86efac; padding: 2px 8px; border-radius: 999px; font-size: 0.8rem; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Telecom Subscription &amp; Churn Analytics</h1>
    <p class="subtitle">Retention, MRR, ARPU, Contract Tenure &amp; High-Churn Cohort Breakdown</p>

    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Total Subscribers</div><div class="kpi-value">{kpis['total_subscribers']:,}</div></div>
      <div class="kpi-card"><div class="kpi-label">Churn Rate</div><div class="kpi-value">{kpis['churn_rate_pct']}%</div></div>
      <div class="kpi-card"><div class="kpi-label">Active MRR</div><div class="kpi-value">${kpis['monthly_recurring_revenue']:,.2f}</div></div>
      <div class="kpi-card"><div class="kpi-label">ARPU</div><div class="kpi-value">${kpis['arpu']:.2f}</div></div>
      <div class="kpi-card"><div class="kpi-label">Avg Contract Tenure</div><div class="kpi-value">{kpis['avg_contract_tenure_months']} mo</div></div>
      <div class="kpi-card"><div class="kpi-label">Average CLV</div><div class="kpi-value">${kpis['avg_clv']:,.2f}</div></div>
    </div>

    <div class="panel">
      <h2>High-Churn Contract Cohorts</h2>
      <table id="cohort-table">
        <thead>
          <tr><th>Contract Type</th><th>Tenure Cohort</th><th>Subscribers</th><th>Churned</th><th>Churn Rate</th><th>Avg CLV</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>

    <div class="panel">
      <h2>Segment &amp; Plan Tier Usage / MRR</h2>
      <table id="segment-table">
        <thead>
          <tr><th>Segment</th><th>Plan Tier</th><th>Subscribers</th><th>Active MRR</th><th>ARPU</th><th>Avg Data (GB)</th><th>Churn Rate</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
  <script>
    const cohorts = {json.dumps(cohort_summary.to_dict(orient="records"))};
    const segments = {json.dumps(segment_summary.to_dict(orient="records"))};

    const cohortBody = document.querySelector("#cohort-table tbody");
    cohorts.forEach(r => {{
      const badge = r.churn_rate_pct >= 30 ? 'badge-high' : 'badge-ok';
      cohortBody.innerHTML += `<tr>
        <td>${{r.contract_type}}</td>
        <td>${{r.tenure_cohort}}</td>
        <td>${{r.subscribers}}</td>
        <td>${{r.churned}}</td>
        <td><span class="${{badge}}">${{r.churn_rate_pct}}%</span></td>
        <td>$${{r.avg_clv.toFixed(2)}}</td>
      </tr>`;
    }});

    const segBody = document.querySelector("#segment-table tbody");
    segments.forEach(r => {{
      segBody.innerHTML += `<tr>
        <td>${{r.customer_segment}}</td>
        <td>${{r.plan_tier}}</td>
        <td>${{r.subscribers}}</td>
        <td>$${{r.mrr.toLocaleString()}}</td>
        <td>$${{r.arpu.toFixed(2)}}</td>
        <td>${{r.avg_data_gb}} GB</td>
        <td>${{r.churn_rate_pct}}%</td>
      </tr>`;
    }});
  </script>
</body>
</html>"""

    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html, encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    cleaned_path = project_root / "data" / "processed" / "telecom_cleaned.csv"
    if not cleaned_path.exists():
        from src.etl_cleaning import main as run_etl

        run_etl()

    clean_df = pd.read_csv(cleaned_path)
    output_html = project_root / "reports" / "telecom_dashboard.html"
    build_html_dashboard(clean_df, output_html)
    print(f"Generated interactive HTML dashboard: {output_html}")


if __name__ == "__main__":
    main()
