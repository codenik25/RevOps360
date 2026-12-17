-- ============================================================================
-- View 01: Base Account-Month MRR & Churn Movement Layer
-- View: marts.vw_account_monthly_mrr
-- Grain: One row per (customer_sk, snapshot_month_end) across 2023-01..2024-12
-- Purpose: Single governed foundation for MRR waterfalls, Opening Base Logo
--          Churn (KPI-004), Retention (KPI-005), ARPC (KPI-008), NRR (KPI-009),
--          GRR (KPI-010), and Expansion MRR (KPI-015).
-- Governance:
--   * Excludes trial subscriptions (is_trial = TRUE) from paying MRR/counts.
--   * Separates strict Account Logo Churn (active paid subs drop from >=1 to 0)
--     from partial Subscription Cancellation (cancelled_sub_mrr_usd while >=1
--     concurrent subscription remains active).
-- ============================================================================

CREATE OR REPLACE VIEW marts.vw_account_monthly_mrr AS
WITH all_months AS (
    SELECT
        date_key AS snapshot_month_key,
        full_date AS snapshot_month_end,
        month_start_date AS snapshot_month_start,
        year_num,
        quarter_num,
        year_quarter,
        month_num,
        year_month
    FROM marts.dim_date
    WHERE is_month_end
      AND full_date BETWEEN DATE '2023-01-31' AND DATE '2024-12-31'
),
acct_sub_agg AS (
    SELECT
        f.snapshot_month_key,
        f.customer_sk,
        SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.mrr_amount_usd ELSE 0 END)::NUMERIC(12, 2) AS ending_mrr_usd,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.is_active_at_month_end) AS ending_paid_subs_count,
        COUNT(*) FILTER (WHERE f.is_trial AND f.is_active_at_month_end) AS ending_trial_subs_count,
        COUNT(*) FILTER (WHERE NOT f.is_trial AND f.churned_in_month_flag) AS cancelled_paid_subs_count,
        SUM(CASE WHEN NOT f.is_trial AND f.churned_in_month_flag THEN f.contracted_mrr_usd ELSE 0 END)::NUMERIC(12, 2) AS cancelled_sub_mrr_usd,
        SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.seats ELSE 0 END) AS active_paid_seats,
        BOOL_OR(f.dq_conflicting_movement_flag) AS has_dq_conflicting_movement
    FROM marts.fact_subscription_monthly f
    GROUP BY f.snapshot_month_key, f.customer_sk
),
spine AS (
    SELECT
        m.snapshot_month_key,
        m.snapshot_month_start,
        m.snapshot_month_end,
        m.year_num,
        m.quarter_num,
        m.year_quarter,
        m.month_num,
        m.year_month,
        c.customer_sk,
        c.account_id,
        c.industry,
        c.country,
        c.signup_date,
        c.channel_sk,
        ch.channel_code,
        COALESCE(a.ending_mrr_usd, 0.00)::NUMERIC(12, 2) AS ending_mrr_usd,
        COALESCE(a.ending_paid_subs_count, 0) AS ending_paid_subs_count,
        COALESCE(a.ending_trial_subs_count, 0) AS ending_trial_subs_count,
        COALESCE(a.cancelled_paid_subs_count, 0) AS cancelled_paid_subs_count,
        COALESCE(a.cancelled_sub_mrr_usd, 0.00)::NUMERIC(12, 2) AS cancelled_sub_mrr_usd,
        COALESCE(a.active_paid_seats, 0) AS active_paid_seats,
        COALESCE(a.has_dq_conflicting_movement, FALSE) AS has_dq_conflicting_movement
    FROM all_months m
    CROSS JOIN marts.dim_customer c
    JOIN marts.dim_channel ch
      ON ch.channel_sk = c.channel_sk
    LEFT JOIN acct_sub_agg a
      ON a.snapshot_month_key = m.snapshot_month_key
     AND a.customer_sk = c.customer_sk
),
lagged AS (
    SELECT
        s.*,
        LAG(s.ending_mrr_usd, 1, 0.00) OVER (
            PARTITION BY s.customer_sk ORDER BY s.snapshot_month_end
        )::NUMERIC(12, 2) AS opening_mrr_usd,
        LAG(s.ending_paid_subs_count, 1, 0) OVER (
            PARTITION BY s.customer_sk ORDER BY s.snapshot_month_end
        ) AS opening_paid_subs_count,
        COALESCE(
            MAX(CASE WHEN s.ending_paid_subs_count > 0 THEN 1 ELSE 0 END) OVER (
                PARTITION BY s.customer_sk
                ORDER BY s.snapshot_month_end
                ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
            ),
            0
        ) AS had_prior_paid_month
    FROM spine s
)
SELECT
    snapshot_month_key,
    snapshot_month_start,
    snapshot_month_end,
    year_num,
    quarter_num,
    year_quarter,
    month_num,
    year_month,
    customer_sk,
    account_id,
    industry,
    country,
    signup_date,
    channel_sk,
    channel_code,
    opening_paid_subs_count,
    ending_paid_subs_count,
    ending_trial_subs_count,
    cancelled_paid_subs_count,
    active_paid_seats,
    opening_mrr_usd,
    ending_mrr_usd,
    (ending_mrr_usd * 12)::NUMERIC(14, 2) AS ending_arr_usd,
    cancelled_sub_mrr_usd,
    (opening_paid_subs_count > 0) AS is_opening_paying_account,
    (ending_paid_subs_count > 0) AS is_ending_paying_account,
    (opening_paid_subs_count > 0 AND ending_paid_subs_count > 0) AS is_retained_opening_account,
    (opening_paid_subs_count > 0 AND ending_paid_subs_count = 0) AS is_account_logo_churn,
    (opening_paid_subs_count = 0 AND ending_paid_subs_count > 0 AND had_prior_paid_month = 0) AS is_new_paying_account,
    (opening_paid_subs_count = 0 AND ending_paid_subs_count > 0 AND had_prior_paid_month = 1) AS is_reactivated_paying_account,
    CASE
        WHEN opening_paid_subs_count = 0 AND ending_paid_subs_count > 0 AND had_prior_paid_month = 0 THEN ending_mrr_usd
        ELSE 0.00
    END::NUMERIC(12, 2) AS new_mrr_usd,
    CASE
        WHEN opening_paid_subs_count = 0 AND ending_paid_subs_count > 0 AND had_prior_paid_month = 1 THEN ending_mrr_usd
        ELSE 0.00
    END::NUMERIC(12, 2) AS reactivated_mrr_usd,
    CASE
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count > 0 AND ending_mrr_usd > opening_mrr_usd
            THEN (ending_mrr_usd - opening_mrr_usd)
        ELSE 0.00
    END::NUMERIC(12, 2) AS expansion_mrr_usd,
    CASE
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count > 0 AND ending_mrr_usd < opening_mrr_usd
            THEN (opening_mrr_usd - ending_mrr_usd)
        ELSE 0.00
    END::NUMERIC(12, 2) AS contraction_mrr_usd,
    CASE
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count = 0 THEN opening_mrr_usd
        ELSE 0.00
    END::NUMERIC(12, 2) AS account_churned_mrr_usd,
    CASE
        WHEN opening_paid_subs_count = 0 AND ending_paid_subs_count > 0 AND had_prior_paid_month = 0 THEN 'New'
        WHEN opening_paid_subs_count = 0 AND ending_paid_subs_count > 0 AND had_prior_paid_month = 1 THEN 'Reactivated'
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count = 0 THEN 'Churned'
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count > 0 AND ending_mrr_usd > opening_mrr_usd THEN 'Expansion'
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count > 0 AND ending_mrr_usd < opening_mrr_usd THEN 'Contraction'
        WHEN opening_paid_subs_count > 0 AND ending_paid_subs_count > 0 THEN 'Flat'
        ELSE 'Inactive'
    END AS account_month_movement_type,
    has_dq_conflicting_movement
FROM lagged;
