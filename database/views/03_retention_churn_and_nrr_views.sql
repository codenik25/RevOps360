-- ============================================================================
-- View Group 03: Churn, Retention, NRR, GRR & Executive Monthly KPIs
-- ============================================================================

-- 7. Customer Churn Monthly (KPI-004 + Subscription Churn Reconciliation)
-- Grain: One row per snapshot month (year_month)
-- Governance:
--   * Strictly separates Opening-Base Account Logo Churn (accounts dropping
--     from >=1 active paid subs to 0) from Subscription-level Churn and
--     logged Churn Events (DQ-003).
CREATE OR REPLACE VIEW marts.vw_customer_churn_monthly AS
WITH sub_opening AS (
    SELECT
        d.date_key AS snapshot_month_key,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.opening_mrr_usd > 0) AS opening_paid_subscriptions,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.churned_in_month_flag AND f.opening_mrr_usd > 0) AS churned_from_opening_paid_subs,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.churned_in_month_flag) AS total_churned_paid_subs
    FROM marts.fact_subscription_monthly f
    JOIN marts.dim_date d
      ON d.date_key = f.snapshot_month_key
    GROUP BY d.date_key
),
churn_events_m AS (
    SELECT
        d.year_month,
        COUNT(*) AS churn_events_logged,
        COUNT(DISTINCT ce.customer_sk) AS accounts_with_churn_event,
        SUM(ce.refund_amount_usd)::NUMERIC(12, 2) AS refund_amount_usd
    FROM marts.fact_churn_event ce
    JOIN marts.dim_date d
      ON d.date_key = ce.churn_date_key
    GROUP BY d.year_month
)
SELECT
    a.snapshot_month_key,
    a.snapshot_month_end,
    a.year_month,
    COUNT(*) FILTER (WHERE a.is_opening_paying_account) AS opening_paying_accounts,
    COUNT(*) FILTER (WHERE a.is_account_logo_churn) AS churned_paying_accounts,
    COUNT(*) FILTER (WHERE a.is_retained_opening_account) AS retained_opening_accounts,
    COUNT(*) FILTER (WHERE a.is_new_paying_account) AS new_paying_accounts,
    COUNT(*) FILTER (WHERE a.is_reactivated_paying_account) AS reactivated_paying_accounts,
    COUNT(*) FILTER (WHERE a.is_ending_paying_account) AS ending_paying_accounts,
    ROUND(
        COUNT(*) FILTER (WHERE a.is_account_logo_churn)::NUMERIC
        / NULLIF(COUNT(*) FILTER (WHERE a.is_opening_paying_account), 0) * 100.0,
        2
    ) AS customer_churn_rate_pct,
    COUNT(*) FILTER (WHERE a.is_opening_paying_account AND a.cancelled_paid_subs_count > 0) AS opening_accounts_with_sub_churn,
    COALESCE(so.opening_paid_subscriptions, 0) AS opening_paid_subscriptions,
    COALESCE(so.churned_from_opening_paid_subs, 0) AS churned_from_opening_paid_subs,
    COALESCE(so.total_churned_paid_subs, 0) AS total_churned_paid_subs,
    ROUND(
        COALESCE(so.churned_from_opening_paid_subs, 0)::NUMERIC
        / NULLIF(so.opening_paid_subscriptions, 0) * 100.0,
        2
    ) AS subscription_churn_rate_pct,
    COALESCE(ce.churn_events_logged, 0) AS churn_events_logged,
    COALESCE(ce.accounts_with_churn_event, 0) AS accounts_with_churn_event,
    COALESCE(ce.refund_amount_usd, 0.00)::NUMERIC(12, 2) AS refund_amount_usd
FROM marts.vw_account_monthly_mrr a
LEFT JOIN sub_opening so
  ON so.snapshot_month_key = a.snapshot_month_key
LEFT JOIN churn_events_m ce
  ON ce.year_month = a.year_month
GROUP BY
    a.snapshot_month_key,
    a.snapshot_month_end,
    a.year_month,
    so.opening_paid_subscriptions,
    so.churned_from_opening_paid_subs,
    so.total_churned_paid_subs,
    ce.churn_events_logged,
    ce.accounts_with_churn_event,
    ce.refund_amount_usd
ORDER BY a.snapshot_month_end;


-- 8. Customer Retention Monthly (KPI-005)
-- Grain: One row per snapshot month (year_month)
-- Exact complement of Opening-Base Customer Churn Rate (Retention % = 100 - Churn %)
CREATE OR REPLACE VIEW marts.vw_customer_retention_monthly AS
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_month,
    opening_paying_accounts,
    retained_opening_accounts,
    churned_paying_accounts,
    ROUND(
        retained_opening_accounts::NUMERIC / NULLIF(opening_paying_accounts, 0) * 100.0,
        2
    ) AS customer_retention_rate_pct,
    customer_churn_rate_pct,
    opening_paid_subscriptions,
    churned_from_opening_paid_subs,
    ROUND(
        (opening_paid_subscriptions - churned_from_opening_paid_subs)::NUMERIC
        / NULLIF(opening_paid_subscriptions, 0) * 100.0,
        2
    ) AS subscription_retention_rate_pct
FROM marts.vw_customer_churn_monthly
ORDER BY snapshot_month_end;


-- 11. Net Revenue Retention (KPI-009)
-- Grain: One row per snapshot month (year_month)
-- Evaluated strictly on the opening paying cohort at t-1 (excludes New & Reactivated MRR)
CREATE OR REPLACE VIEW marts.vw_net_revenue_retention_monthly AS
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_quarter,
    year_month,
    COUNT(*) FILTER (WHERE is_opening_paying_account) AS opening_paying_accounts,
    SUM(opening_mrr_usd)::NUMERIC(14, 2) AS opening_mrr_usd,
    SUM(expansion_mrr_usd)::NUMERIC(14, 2) AS cohort_expansion_mrr_usd,
    SUM(contraction_mrr_usd)::NUMERIC(14, 2) AS cohort_contraction_mrr_usd,
    SUM(account_churned_mrr_usd)::NUMERIC(14, 2) AS cohort_churned_mrr_usd,
    (
        SUM(opening_mrr_usd)
        + SUM(expansion_mrr_usd)
        - SUM(contraction_mrr_usd)
        - SUM(account_churned_mrr_usd)
    )::NUMERIC(14, 2) AS retained_net_mrr_usd,
    ROUND(
        (
            SUM(opening_mrr_usd)
            + SUM(expansion_mrr_usd)
            - SUM(contraction_mrr_usd)
            - SUM(account_churned_mrr_usd)
        ) / NULLIF(SUM(opening_mrr_usd), 0) * 100.0,
        2
    ) AS nrr_pct
FROM marts.vw_account_monthly_mrr
GROUP BY snapshot_month_key, snapshot_month_end, year_quarter, year_month
ORDER BY snapshot_month_end;


-- 12. Gross Revenue Retention (KPI-010)
-- Grain: One row per snapshot month (year_month)
-- Evaluated strictly on the opening paying cohort at t-1 (excludes Expansion, New & Reactivated)
CREATE OR REPLACE VIEW marts.vw_gross_revenue_retention_monthly AS
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_quarter,
    year_month,
    COUNT(*) FILTER (WHERE is_opening_paying_account) AS opening_paying_accounts,
    SUM(opening_mrr_usd)::NUMERIC(14, 2) AS opening_mrr_usd,
    SUM(contraction_mrr_usd)::NUMERIC(14, 2) AS cohort_contraction_mrr_usd,
    SUM(account_churned_mrr_usd)::NUMERIC(14, 2) AS cohort_churned_mrr_usd,
    (
        SUM(opening_mrr_usd)
        - SUM(contraction_mrr_usd)
        - SUM(account_churned_mrr_usd)
    )::NUMERIC(14, 2) AS retained_gross_mrr_usd,
    ROUND(
        (
            SUM(opening_mrr_usd)
            - SUM(contraction_mrr_usd)
            - SUM(account_churned_mrr_usd)
        ) / NULLIF(SUM(opening_mrr_usd), 0) * 100.0,
        2
    ) AS grr_pct
FROM marts.vw_account_monthly_mrr
GROUP BY snapshot_month_key, snapshot_month_end, year_quarter, year_month
ORDER BY snapshot_month_end;


-- Unified Executive Monthly KPI Summary (Single Governed Scorecard)
-- Grain: One row per snapshot month (year_month)
CREATE OR REPLACE VIEW marts.vw_executive_kpi_monthly AS
SELECT
    m.snapshot_month_key,
    m.snapshot_month_end,
    m.year_quarter,
    m.year_month,
    m.active_paying_accounts,
    m.active_paid_subscriptions,
    m.active_trial_subscriptions,
    m.mrr_usd,
    m.arr_usd,
    m.arpc_usd,
    g.net_new_mrr_usd,
    g.mom_mrr_growth_pct,
    ec.new_mrr_usd,
    ec.expansion_mrr_usd,
    ec.reactivated_mrr_usd,
    ec.contraction_mrr_usd,
    ec.account_churned_mrr_usd,
    ec.cancelled_sub_mrr_usd,
    ch.opening_paying_accounts,
    ch.churned_paying_accounts,
    ch.customer_churn_rate_pct,
    ret.customer_retention_rate_pct,
    ch.subscription_churn_rate_pct,
    nrr.nrr_pct,
    grr.grr_pct
FROM marts.vw_mrr_monthly m
JOIN marts.vw_revenue_growth_monthly g
  ON g.snapshot_month_key = m.snapshot_month_key
JOIN marts.vw_expansion_contraction_monthly ec
  ON ec.snapshot_month_key = m.snapshot_month_key
JOIN marts.vw_customer_churn_monthly ch
  ON ch.snapshot_month_key = m.snapshot_month_key
JOIN marts.vw_customer_retention_monthly ret
  ON ret.snapshot_month_key = m.snapshot_month_key
JOIN marts.vw_net_revenue_retention_monthly nrr
  ON nrr.snapshot_month_key = m.snapshot_month_key
JOIN marts.vw_gross_revenue_retention_monthly grr
  ON grr.snapshot_month_key = m.snapshot_month_key
ORDER BY m.snapshot_month_end;
