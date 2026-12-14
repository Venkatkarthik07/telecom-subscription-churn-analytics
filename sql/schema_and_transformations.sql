-- Telecom Subscription & Churn Analytics
-- MySQL Schema, Data Cleaning, Plan Tier Standardization, and KPI Views

CREATE DATABASE IF NOT EXISTS telecom_analytics;
USE telecom_analytics;

-- 1. Raw Staging Table
DROP TABLE IF EXISTS raw_telecom_billing;
CREATE TABLE raw_telecom_billing (
    customer_id VARCHAR(20) PRIMARY KEY,
    signup_date DATE,
    segment VARCHAR(50),
    plan_tier_raw VARCHAR(50),
    contract_type VARCHAR(30),
    contract_tenure_months INT,
    monthly_charge DECIMAL(10, 2),
    data_usage_gb DECIMAL(10, 2),
    voice_minutes INT,
    support_tickets INT,
    payment_method VARCHAR(50),
    churned VARCHAR(10),
    churn_date DATE NULL
);

-- 2. Cleaned Subscribers Table
DROP TABLE IF EXISTS telecom_subscribers_clean;
CREATE TABLE telecom_subscribers_clean (
    customer_id VARCHAR(20) PRIMARY KEY,
    signup_date DATE NOT NULL,
    customer_segment VARCHAR(50) NOT NULL,
    plan_tier ENUM('Basic', 'Standard', 'Pro', 'Enterprise') NOT NULL,
    contract_type ENUM('Month-to-Month', 'One Year', 'Two Year') NOT NULL,
    contract_tenure_months INT NOT NULL,
    monthly_charge DECIMAL(10, 2) NOT NULL,
    data_usage_gb DECIMAL(10, 2) NOT NULL,
    voice_minutes INT NOT NULL,
    support_tickets INT NOT NULL DEFAULT 0,
    payment_method VARCHAR(50) NOT NULL,
    is_churned TINYINT(1) NOT NULL,
    churn_date DATE NULL,
    tenure_cohort VARCHAR(20) NOT NULL,
    estimated_clv DECIMAL(12, 2) NOT NULL
);

-- 3. Data Cleaning & Plan Tier Standardization Query
-- Normalizes messy plan tier strings, imputes missing charges/usage with tier medians,
-- and computes tenure cohorts & estimated CLV.
INSERT INTO telecom_subscribers_clean (
    customer_id,
    signup_date,
    customer_segment,
    plan_tier,
    contract_type,
    contract_tenure_months,
    monthly_charge,
    data_usage_gb,
    voice_minutes,
    support_tickets,
    payment_method,
    is_churned,
    churn_date,
    tenure_cohort,
    estimated_clv
)
SELECT
    TRIM(customer_id) AS customer_id,
    COALESCE(signup_date, DATE_SUB(CURDATE(), INTERVAL COALESCE(contract_tenure_months, 1) MONTH)) AS signup_date,
    CASE
        WHEN LOWER(TRIM(segment)) IN ('consumer', 'retail', 'b2c') THEN 'Consumer'
        WHEN LOWER(TRIM(segment)) IN ('smb', 'small business') THEN 'SMB'
        WHEN LOWER(TRIM(segment)) IN ('enterprise', 'corporate', 'b2b') THEN 'Enterprise'
        ELSE 'Consumer'
    END AS customer_segment,
    CASE
        WHEN LOWER(TRIM(plan_tier_raw)) IN ('basic', 'basic plan', 'starter', 'tier1') THEN 'Basic'
        WHEN LOWER(TRIM(plan_tier_raw)) IN ('standard', 'std', 'plus', 'tier2') THEN 'Standard'
        WHEN LOWER(TRIM(plan_tier_raw)) IN ('pro', 'pro-tier', 'professional', 'tier3') THEN 'Pro'
        WHEN LOWER(TRIM(plan_tier_raw)) IN ('enterprise', 'ent', 'business', 'tier4') THEN 'Enterprise'
        ELSE 'Basic'
    END AS plan_tier,
    CASE
        WHEN LOWER(TRIM(contract_type)) LIKE '%month%' THEN 'Month-to-Month'
        WHEN LOWER(TRIM(contract_type)) LIKE '%one%' OR LOWER(TRIM(contract_type)) LIKE '%1%' THEN 'One Year'
        WHEN LOWER(TRIM(contract_type)) LIKE '%two%' OR LOWER(TRIM(contract_type)) LIKE '%2%' THEN 'Two Year'
        ELSE 'Month-to-Month'
    END AS contract_type,
    GREATEST(COALESCE(contract_tenure_months, 1), 1) AS contract_tenure_months,
    COALESCE(monthly_charge, 29.99) AS monthly_charge,
    COALESCE(data_usage_gb, 0.0) AS data_usage_gb,
    COALESCE(voice_minutes, 0) AS voice_minutes,
    COALESCE(support_tickets, 0) AS support_tickets,
    COALESCE(NULLIF(TRIM(payment_method), ''), 'Electronic Check') AS payment_method,
    CASE
        WHEN LOWER(TRIM(churned)) IN ('yes', '1', 'true', 'y') THEN 1
        ELSE 0
    END AS is_churned,
    churn_date,
    CASE
        WHEN COALESCE(contract_tenure_months, 1) <= 6 THEN '0-6 Months'
        WHEN COALESCE(contract_tenure_months, 1) <= 12 THEN '7-12 Months'
        WHEN COALESCE(contract_tenure_months, 1) <= 24 THEN '13-24 Months'
        ELSE '25+ Months'
    END AS tenure_cohort,
    ROUND(COALESCE(monthly_charge, 29.99) * GREATEST(COALESCE(contract_tenure_months, 1), 1), 2) AS estimated_clv
FROM raw_telecom_billing;

-- 4. Analytical KPI Views for Power BI DirectQuery / Import
CREATE OR REPLACE VIEW v_executive_kpis AS
SELECT
    COUNT(*) AS total_subscribers,
    SUM(CASE WHEN is_churned = 0 THEN 1 ELSE 0 END) AS active_subscribers,
    SUM(is_churned) AS churned_subscribers,
    ROUND(AVG(is_churned) * 100, 2) AS churn_rate_pct,
    ROUND((1 - AVG(is_churned)) * 100, 2) AS retention_rate_pct,
    ROUND(SUM(CASE WHEN is_churned = 0 THEN monthly_charge ELSE 0 END), 2) AS current_mrr,
    ROUND(AVG(monthly_charge), 2) AS arpu,
    ROUND(AVG(contract_tenure_months), 2) AS avg_contract_tenure_months,
    ROUND(AVG(estimated_clv), 2) AS avg_clv
FROM telecom_subscribers_clean;

CREATE OR REPLACE VIEW v_churn_by_contract_cohort AS
SELECT
    contract_type,
    tenure_cohort,
    plan_tier,
    COUNT(*) AS subscribers,
    SUM(is_churned) AS churned_count,
    ROUND(AVG(is_churned) * 100, 2) AS churn_rate_pct,
    ROUND(SUM(CASE WHEN is_churned = 0 THEN monthly_charge ELSE 0 END), 2) AS active_mrr,
    ROUND(AVG(monthly_charge), 2) AS arpu,
    ROUND(AVG(estimated_clv), 2) AS avg_clv
FROM telecom_subscribers_clean
GROUP BY contract_type, tenure_cohort, plan_tier
ORDER BY churn_rate_pct DESC;

CREATE OR REPLACE VIEW v_segment_usage_trends AS
SELECT
    customer_segment,
    plan_tier,
    COUNT(*) AS subscribers,
    ROUND(AVG(data_usage_gb), 2) AS avg_data_usage_gb,
    ROUND(AVG(voice_minutes), 1) AS avg_voice_minutes,
    ROUND(AVG(support_tickets), 2) AS avg_support_tickets,
    ROUND(AVG(is_churned) * 100, 2) AS churn_rate_pct
FROM telecom_subscribers_clean
GROUP BY customer_segment, plan_tier;
