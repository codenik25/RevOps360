-- ============================================================================
-- View Group 02: Revenue, ARR, Growth, Plan, Region, Expansion & Contraction
-- ============================================================================

-- 1. Monthly Recurring Revenue (KPI-001) & ARPC (KPI-008)
-- Grain: One row per snapshot month (year_month)
CREATE OR REPLACE VIEW marts.vw_mrr_monthly AS
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_num,
    quarter_num,
    year_quarter,
    year_month,
    COUNT(*) FILTER (WHERE is_ending_paying_account) AS active_paying_accounts,
    SUM(ending_paid_subs_count) AS active_paid_subscriptions,
    SUM(ending_trial_subs_count) AS active_trial_subscriptions,
    SUM(active_paid_seats) AS active_paid_seats,
    SUM(ending_mrr_usd)::NUMERIC(14, 2) AS mrr_usd,
    SUM(ending_arr_usd)::NUMERIC(16, 2) AS arr_usd,
    ROUND(
        SUM(ending_mrr_usd) / NULLIF(COUNT(*) FILTER (WHERE is_ending_paying_account), 0),
        2
    ) AS arpc_usd
FROM marts.vw_account_monthly_mrr
GROUP BY
    snapshot_month_key,
    snapshot_month_end,
    year_num,
    quarter_num,
    year_quarter,
    year_month
ORDER BY snapshot_month_end;


-- 2. ARR Trends (KPI-002)
-- Grain: One row per snapshot month (year_month)
CREATE OR REPLACE VIEW marts.vw_arr_trends AS
WITH monthly AS (
    SELECT
        snapshot_month_key,
        snapshot_month_end,
        year_num,
        year_quarter,
        year_month,
        active_paying_accounts,
        active_paid_subscriptions,
        mrr_usd,
        arr_usd,
        LAG(arr_usd) OVER (ORDER BY snapshot_month_end) AS prev_month_arr_usd,
        LAG(arr_usd, 3) OVER (ORDER BY snapshot_month_end) AS prev_quarter_arr_usd,
        LAG(arr_usd, 12) OVER (ORDER BY snapshot_month_end) AS prev_year_arr_usd
    FROM marts.vw_mrr_monthly
)
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_num,
    year_quarter,
    year_month,
    active_paying_accounts,
    active_paid_subscriptions,
    mrr_usd,
    arr_usd,
    prev_month_arr_usd,
    (arr_usd - COALESCE(prev_month_arr_usd, 0))::NUMERIC(16, 2) AS mom_net_new_arr_usd,
    ROUND(
        (arr_usd - prev_month_arr_usd) / NULLIF(prev_month_arr_usd, 0) * 100.0,
        2
    ) AS mom_arr_growth_pct,
    ROUND(
        (arr_usd - prev_quarter_arr_usd) / NULLIF(prev_quarter_arr_usd, 0) * 100.0,
        2
    ) AS qoq_arr_growth_pct,
    ROUND(
        (arr_usd - prev_year_arr_usd) / NULLIF(prev_year_arr_usd, 0) * 100.0,
        2
    ) AS yoy_arr_growth_pct
FROM monthly
ORDER BY snapshot_month_end;


-- 3. Revenue Growth Rate (KPI-003)
-- Grain: One row per snapshot month (year_month)
CREATE OR REPLACE VIEW marts.vw_revenue_growth_monthly AS
WITH base AS (
    SELECT
        snapshot_month_key,
        snapshot_month_end,
        year_quarter,
        year_month,
        mrr_usd AS ending_mrr_usd,
        LAG(mrr_usd) OVER (ORDER BY snapshot_month_end) AS opening_mrr_usd
    FROM marts.vw_mrr_monthly
),
rates AS (
    SELECT
        *,
        (ending_mrr_usd - COALESCE(opening_mrr_usd, 0))::NUMERIC(14, 2) AS net_new_mrr_usd,
        ROUND(
            (ending_mrr_usd - opening_mrr_usd) / NULLIF(opening_mrr_usd, 0) * 100.0,
            2
        ) AS mom_mrr_growth_pct
    FROM base
)
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_quarter,
    year_month,
    opening_mrr_usd,
    ending_mrr_usd,
    net_new_mrr_usd,
    mom_mrr_growth_pct,
    ROUND(
        AVG(mom_mrr_growth_pct) OVER (
            ORDER BY snapshot_month_end ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3m_avg_growth_pct
FROM rates
ORDER BY snapshot_month_end;


-- 4. Expansion & Contraction Revenue Waterfall (KPI-015 & movements)
-- Grain: One row per snapshot month (year_month)
CREATE OR REPLACE VIEW marts.vw_expansion_contraction_monthly AS
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_quarter,
    year_month,
    SUM(opening_mrr_usd)::NUMERIC(14, 2) AS opening_mrr_usd,
    SUM(new_mrr_usd)::NUMERIC(14, 2) AS new_mrr_usd,
    SUM(reactivated_mrr_usd)::NUMERIC(14, 2) AS reactivated_mrr_usd,
    SUM(expansion_mrr_usd)::NUMERIC(14, 2) AS expansion_mrr_usd,
    SUM(contraction_mrr_usd)::NUMERIC(14, 2) AS contraction_mrr_usd,
    SUM(account_churned_mrr_usd)::NUMERIC(14, 2) AS account_churned_mrr_usd,
    SUM(cancelled_sub_mrr_usd)::NUMERIC(14, 2) AS cancelled_sub_mrr_usd,
    SUM(ending_mrr_usd)::NUMERIC(14, 2) AS ending_mrr_usd,
    (SUM(ending_mrr_usd) - SUM(opening_mrr_usd))::NUMERIC(14, 2) AS net_new_mrr_usd,
    COUNT(*) FILTER (WHERE has_dq_conflicting_movement) AS accounts_with_dq004_flag
FROM marts.vw_account_monthly_mrr
GROUP BY snapshot_month_key, snapshot_month_end, year_quarter, year_month
ORDER BY snapshot_month_end;


-- 5. Revenue by Plan (Tier & Billing Frequency)
-- Grain: One row per (year_month, plan_tier, billing_frequency)
-- Excludes trial subscriptions from paying MRR/ARR; tracks trial count separately.
CREATE OR REPLACE VIEW marts.vw_revenue_by_plan AS
WITH plan_monthly AS (
    SELECT
        d.date_key AS snapshot_month_key,
        d.month_end_date AS snapshot_month_end,
        d.year_month,
        p.plan_tier,
        p.billing_frequency,
        p.tier_rank,
        COUNT(DISTINCT f.customer_sk) FILTER (WHERE NOT f.is_trial AND f.is_active_at_month_end) AS active_paying_accounts,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.is_active_at_month_end) AS active_paid_subscriptions,
        COUNT(*) FILTER (WHERE f.is_trial AND f.is_active_at_month_end) AS active_trial_subscriptions,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.churned_in_month_flag) AS churned_paid_subscriptions,
        SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.seats ELSE 0 END) AS active_paid_seats,
        SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.mrr_amount_usd ELSE 0 END)::NUMERIC(14, 2) AS mrr_usd,
        SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.arr_amount_usd ELSE 0 END)::NUMERIC(16, 2) AS arr_usd
    FROM marts.fact_subscription_monthly f
    JOIN marts.dim_date d
      ON d.date_key = f.snapshot_month_key
    JOIN marts.dim_plan p
      ON p.plan_sk = f.plan_sk
    GROUP BY
        d.date_key,
        d.month_end_date,
        d.year_month,
        p.plan_tier,
        p.billing_frequency,
        p.tier_rank
)
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_month,
    plan_tier,
    billing_frequency,
    tier_rank,
    active_paying_accounts,
    active_paid_subscriptions,
    active_trial_subscriptions,
    churned_paid_subscriptions,
    active_paid_seats,
    mrr_usd,
    arr_usd,
    ROUND(
        mrr_usd / NULLIF(SUM(mrr_usd) OVER (PARTITION BY snapshot_month_key), 0) * 100.0,
        2
    ) AS mrr_share_pct
FROM plan_monthly
ORDER BY snapshot_month_end, tier_rank, billing_frequency;


-- 6. Revenue by Region (Country)
-- Grain: One row per (year_month, country)
CREATE OR REPLACE VIEW marts.vw_revenue_by_region AS
WITH region_monthly AS (
    SELECT
        snapshot_month_key,
        snapshot_month_end,
        year_month,
        country,
        COUNT(*) FILTER (WHERE is_ending_paying_account) AS active_paying_accounts,
        SUM(ending_paid_subs_count) AS active_paid_subscriptions,
        SUM(active_paid_seats) AS active_paid_seats,
        SUM(ending_mrr_usd)::NUMERIC(14, 2) AS mrr_usd,
        SUM(ending_arr_usd)::NUMERIC(16, 2) AS arr_usd
    FROM marts.vw_account_monthly_mrr
    GROUP BY snapshot_month_key, snapshot_month_end, year_month, country
)
SELECT
    snapshot_month_key,
    snapshot_month_end,
    year_month,
    country,
    active_paying_accounts,
    active_paid_subscriptions,
    active_paid_seats,
    mrr_usd,
    arr_usd,
    ROUND(mrr_usd / NULLIF(active_paying_accounts, 0), 2) AS arpc_usd,
    ROUND(
        mrr_usd / NULLIF(SUM(mrr_usd) OVER (PARTITION BY snapshot_month_key), 0) * 100.0,
        2
    ) AS mrr_share_pct
FROM region_monthly
ORDER BY snapshot_month_end, mrr_usd DESC;
