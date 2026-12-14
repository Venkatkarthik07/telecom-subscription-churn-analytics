const controls = {
  segment: document.getElementById("filter-segment"),
  plan_tier: document.getElementById("filter-plan"),
  contract_type: document.getElementById("filter-contract"),
  tenure_cohort: document.getElementById("filter-cohort"),
  payment_method: document.getElementById("filter-payment"),
};

async function loadDashboard() {
  const params = new URLSearchParams();
  for (const [key, el] of Object.entries(controls)) {
    params.set(key, el.value);
  }
  const res = await fetch(`/api/kpis?${params.toString()}`);
  const data = await res.json();
  const k = data.kpis;

  document.getElementById("kpi-total").textContent = Number(k.total_subscribers).toLocaleString();
  document.getElementById("kpi-churn").textContent = `${k.churn_rate_pct}%`;
  document.getElementById("kpi-mrr").textContent = `$${Number(k.monthly_recurring_revenue).toLocaleString()}`;
  document.getElementById("kpi-arpu").textContent = `$${Number(k.arpu).toFixed(2)}`;
  document.getElementById("kpi-tenure").textContent = `${k.avg_contract_tenure_months} mo`;
  document.getElementById("kpi-clv").textContent = `$${Number(k.avg_clv).toLocaleString()}`;

  const planBars = document.getElementById("plan-bars");
  planBars.innerHTML = "";
  if (!data.plans.length) {
    planBars.innerHTML = "<p style='color:#94a3b8'>No matching subscribers for selected filters.</p>";
  } else {
    data.plans.forEach((p) => {
      const width = Math.min(Math.max(p.churn_rate_pct, 2), 100);
      planBars.innerHTML += `
        <div class="bar-row">
          <div class="bar-meta">
            <span><strong>${p.plan_tier}</strong> (${p.subscribers} subs · $${Number(p.active_mrr).toLocaleString()} MRR)</span>
            <span>${p.churn_rate_pct}% churn</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${width}%"></div></div>
        </div>`;
    });
  }

  const cohortBody = document.getElementById("cohort-body");
  cohortBody.innerHTML = "";
  data.cohorts.forEach((c) => {
    const cls = c.churn_rate_pct >= 35 ? "pill-high" : "pill-ok";
    cohortBody.innerHTML += `
      <tr>
        <td>${c.contract_type}</td>
        <td>${c.tenure_cohort}</td>
        <td>${c.subscribers}</td>
        <td><span class="${cls}">${c.churn_rate_pct}%</span></td>
        <td>$${Number(c.avg_clv).toFixed(2)}</td>
      </tr>`;
  });

  const riskBody = document.getElementById("risk-body");
  riskBody.innerHTML = "";
  data.high_risk_sample.forEach((r) => {
    const status = r.is_churned === 1 ? '<span class="pill-high">Churned</span>' : '<span class="pill-ok">Active</span>';
    riskBody.innerHTML += `
      <tr>
        <td>${r.customer_id}</td>
        <td>${r.customer_segment}</td>
        <td>${r.plan_tier}</td>
        <td>${r.contract_type}</td>
        <td>${r.contract_tenure_months}</td>
        <td>$${Number(r.monthly_charge).toFixed(2)}</td>
        <td>${r.support_tickets}</td>
        <td>${status}</td>
      </tr>`;
  });
}

Object.values(controls).forEach((el) => el.addEventListener("change", loadDashboard));
document.getElementById("reset-filters").addEventListener("click", () => {
  Object.values(controls).forEach((el) => { el.value = "All"; });
  loadDashboard();
});

loadDashboard();
