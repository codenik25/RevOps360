-- ============================================================================
-- View Group 04: Customer Acquisition, Cohorts, CLV & Customer Segmentation
-- ============================================================================

-- 6. Customer Acquisition Trends
-- Grain: One row per (year_month, channel_code)
-- Tracks signups (by signup_date) AND first-paid conversions (by first paid month).
-- Note: CAC & Campaign ROI are excluded (Pending SRC-008).
CREATE OR REPLACE VIEW marts.vw_customer_acquisition_monthly AS
WITH months AS (
    SELECT DISTINCT year_month, month_start_date, month_end_date
    FROM marts.dim_date
    WHERE is_month_end
      AND full_date BETWEEN DATE '2023-01-31' AND DATE '2024-12-31'
),
signups AS (
    SELECT
        TO_CHAR(c.signup_date, 'YYYY-MM') AS year_month,
        ch.channel_code,
        COUNT(*) AS total_signups,
        COUNT(*) FILTER (WHERE c.initial_is_trial) AS trial_signups
    FROM marts.dim_customer c
    JOIN marts.dim_channel ch
      ON ch.channel_sk = c.channel_sk
    GROUP BY 1, 2
),
first_paid AS (
    SELECT
        customer_sk,
        channel_code,
        MIN(year_month) AS first_paid_month
    FROM marts.vw_account_monthly_mrr
    WHERE is_ending_paying_account
    GROUP BY customer_sk, channel_code
),
new_paid_agg AS (
    SELECT
        a.year_month,
        a.channel_code,
        COUNT(*) FILTER (WHERE a.is_new_paying_account) AS new_paying_accounts,
        SUM(a.new_mrr_usd)::NUMERIC(14, 2) AS new_paid_mrr_usd
    FROM marts.vw_account_monthly_mrr a
    GROUP BY 1, 2
),
trial_converted AS (
    SELECT
        TO_CHAR(c.signup_date, 'YYYY-MM') AS year_month,
        ch.channel_code,
        COUNT(*) FILTER (WHERE c.initial_is_trial AND fp.customer_sk IS NOT NULL) AS trial_signups_converted_to_paid
    FROM marts.dim_customer c
    JOIN marts.dim_channel ch
      ON ch.channel_sk = c.channel_sk
    LEFT JOIN first_paid fp
      ON fp.customer_sk = c.customer_sk
    GROUP BY 1, 2
)
SELECT
    m.month_end_date AS snapshot_month_end,
    m.year_month,
    ch.channel_code,
    ch.channel_group,
    COALESCE(s.total_signups, 0) AS total_signups,
    COALESCE(s.trial_signups, 0) AS trial_signups,
    COALESCE(tc.trial_signups_converted_to_paid, 0) AS trial_signups_converted_to_paid,
    ROUND(
        COALESCE(tc.trial_signups_converted_to_paid, 0)::NUMERIC
        / NULLIF(s.trial_signups, 0) * 100.0,
        2
    ) AS trial_to_paid_proxy_pct,
    COALESCE(np.new_paying_accounts, 0) AS new_paying_accounts,
    COALESCE(np.new_paid_mrr_usd, 0.00)::NUMERIC(14, 2) AS new_paid_mrr_usd
FROM months m
CROSS JOIN marts.dim_channel ch
LEFT JOIN signups s
  ON s.year_month = m.year_month AND s.channel_code = ch.channel_code
LEFT JOIN new_paid_agg np
  ON np.year_month = m.year_month AND np.channel_code = ch.channel_code
LEFT JOIN trial_converted tc
  ON tc.year_month = m.year_month AND tc.channel_code = ch.channel_code
ORDER BY m.month_end_date, ch.channel_code;


-- 9. Monthly Customer Cohorts (Retention & Net Dollar Retention Curves)
-- Grain: One row per (cohort_month, months_since_first_paid)
-- Anchored on each customer's first paying month so M+0 equals 100.00% paying retention.
CREATE OR REPLACE VIEW marts.vw_cohort_retention_matrix AS
WITH first_paid AS (
    SELECT
        customer_sk,
        MIN(snapshot_month_start) AS cohort_month_start,
        MIN(year_month) AS cohort_year_month
    FROM marts.vw_account_monthly_mrr
    WHERE is_ending_paying_account
    GROUP BY customer_sk
),
cohort_base AS (
    SELECT
        fp.cohort_month_start,
        fp.cohort_year_month,
        COUNT(DISTINCT fp.customer_sk) AS cohort_paying_accounts,
        SUM(a.ending_mrr_usd)::NUMERIC(14, 2) AS cohort_initial_mrr_usd
    FROM first_paid fp
    JOIN marts.vw_account_monthly_mrr a
      ON a.customer_sk = fp.customer_sk
     AND a.snapshot_month_start = fp.cohort_month_start
    GROUP BY fp.cohort_month_start, fp.cohort_year_month
),
cohort_activity AS (
    SELECT
        fp.cohort_month_start,
        fp.cohort_year_month,
        a.year_month AS activity_year_month,
        (
            (EXTRACT(YEAR FROM a.snapshot_month_start)::INT - EXTRACT(YEAR FROM fp.cohort_month_start)::INT) * 12
            + (EXTRACT(MONTH FROM a.snapshot_month_start)::INT - EXTRACT(MONTH FROM fp.cohort_month_start)::INT)
        ) AS months_since_first_paid,
        COUNT(DISTINCT a.customer_sk) FILTER (WHERE a.is_ending_paying_account) AS retained_paying_accounts,
        SUM(a.ending_mrr_usd)::NUMERIC(14, 2) AS cohort_mrr_usd
    FROM first_paid fp
    JOIN marts.vw_account_monthly_mrr a
      ON a.customer_sk = fp.customer_sk
     AND a.snapshot_month_start >= fp.cohort_month_start
    GROUP BY 1, 2, 3, 4
)
SELECT
    ca.cohort_year_month,
    ca.months_since_first_paid,
    ca.activity_year_month,
    cb.cohort_paying_accounts,
    ca.retained_paying_accounts,
    ROUND(
        ca.retained_paying_accounts::NUMERIC / NULLIF(cb.cohort_paying_accounts, 0) * 100.0,
        2
    ) AS logo_retention_pct,
    cb.cohort_initial_mrr_usd,
    ca.cohort_mrr_usd,
    ROUND(
        ca.cohort_mrr_usd / NULLIF(cb.cohort_initial_mrr_usd, 0) * 100.0,
        2
    ) AS cohort_nrr_pct
FROM cohort_activity ca
JOIN cohort_base cb
  ON cb.cohort_month_start = ca.cohort_month_start
ORDER BY ca.cohort_year_month, ca.months_since_first_paid;


-- 10. Customer Lifetime Value (KPI-007 — Gross Revenue CLV)
-- Grain: One row per (segment_type, segment_value) across Overall, Industry,
--        Country, Channel, and Primary Plan Tier.
-- Governance:
--   * Gross Margin % is TBD (defaults to 100% Gross Revenue CLV).
--   * Exposes strict logo-churn CLV (NULL when segment logo churn = 0, never
--     fabricated), subscription-churn implied CLV, and empirical cumulative MRR.
CREATE OR REPLACE VIEW marts.vw_customer_lifetime_value AS
WITH latest_month AS (
    SELECT MAX(snapshot_month_key) AS max_month_key
    FROM marts.vw_account_monthly_mrr
),
acct_primary_plan AS (
    -- Latest active paid plan tier per account (highest MRR, then tier_rank)
    SELECT DISTINCT ON (f.customer_sk)
        f.customer_sk,
        p.plan_tier AS primary_plan_tier
    FROM marts.fact_subscription_monthly f
    JOIN latest_month lm ON f.snapshot_month_key = lm.max_month_key
    JOIN marts.dim_plan p ON p.plan_sk = f.plan_sk
    WHERE NOT f.is_trial AND f.is_active_at_month_end
    ORDER BY f.customer_sk, f.mrr_amount_usd DESC, p.tier_rank DESC
),
acct_realized AS (
    SELECT
        customer_sk,
        SUM(ending_mrr_usd)::NUMERIC(14, 2) AS realized_mrr_sum_usd
    FROM marts.vw_account_monthly_mrr
    GROUP BY customer_sk
),
enriched AS (
    SELECT
        a.*,
        COALESCE(app.primary_plan_tier, 'Unassigned') AS primary_plan_tier,
        ar.realized_mrr_sum_usd
    FROM marts.vw_account_monthly_mrr a
    LEFT JOIN acct_primary_plan app ON app.customer_sk = a.customer_sk
    LEFT JOIN acct_realized ar ON ar.customer_sk = a.customer_sk
),
segmented AS (
    SELECT 'Overall'::TEXT AS segment_type, 'All Accounts'::TEXT AS segment_value, e.* FROM enriched e
    UNION ALL
    SELECT 'Industry', e.industry, e.* FROM enriched e
    UNION ALL
    SELECT 'Country', e.country, e.* FROM enriched e
    UNION ALL
    SELECT 'Channel', e.channel_code, e.* FROM enriched e
    UNION ALL
    SELECT 'Primary Plan Tier', e.primary_plan_tier, e.* FROM enriched e
),
latest_arpc AS (
    SELECT
        segment_type,
        segment_value,
        COUNT(*) FILTER (WHERE is_ending_paying_account) AS latest_paying_accounts,
        SUM(ending_mrr_usd)::NUMERIC(14, 2) AS latest_mrr_usd,
        ROUND(
            SUM(ending_mrr_usd) / NULLIF(COUNT(*) FILTER (WHERE is_ending_paying_account), 0),
            2
        ) AS latest_arpc_usd,
        ROUND(AVG(realized_mrr_sum_usd), 2) AS avg_realized_cumulative_mrr_usd
    FROM segmented s
    JOIN latest_month lm ON s.snapshot_month_key = lm.max_month_key
    GROUP BY 1, 2
),
churn_rates AS (
    SELECT
        segment_type,
        segment_value,
        SUM(CASE WHEN is_opening_paying_account THEN 1 ELSE 0 END) AS opening_account_months,
        SUM(CASE WHEN is_account_logo_churn THEN 1 ELSE 0 END) AS logo_churn_events,
        SUM(opening_paid_subs_count) AS opening_sub_months,
        SUM(cancelled_paid_subs_count) AS cancelled_paid_subs
    FROM segmented
    GROUP BY 1, 2
)
SELECT
    la.segment_type,
    la.segment_value,
    la.latest_paying_accounts,
    la.latest_mrr_usd,
    la.latest_arpc_usd,
    ROUND(
        cr.logo_churn_events::NUMERIC / NULLIF(cr.opening_account_months, 0) * 100.0,
        4
    ) AS avg_monthly_logo_churn_pct,
    ROUND(
        la.latest_arpc_usd / NULLIF(cr.logo_churn_events::NUMERIC / NULLIF(cr.opening_account_months, 0), 0),
        2
    ) AS gross_revenue_clv_logo_usd,
    ROUND(
        cr.cancelled_paid_subs::NUMERIC / NULLIF(cr.opening_sub_months, 0) * 100.0,
        4
    ) AS avg_monthly_sub_churn_pct,
    ROUND(
        la.latest_arpc_usd / NULLIF(cr.cancelled_paid_subs::NUMERIC / NULLIF(cr.opening_sub_months, 0), 0),
        2
    ) AS sub_churn_implied_clv_usd,
    la.avg_realized_cumulative_mrr_usd
FROM latest_arpc la
JOIN churn_rates cr
  ON cr.segment_type = la.segment_type
 AND cr.segment_value = la.segment_value
ORDER BY la.segment_type, la.latest_mrr_usd DESC;


-- 16. Customer Segmentation (Latest Snapshot Account Segmentation)
-- Grain: One row per (industry, country, initial_plan_tier, channel_code)
CREATE OR REPLACE VIEW marts.vw_customer_segmentation AS
WITH latest_month AS (
    SELECT MAX(snapshot_month_key) AS max_month_key
    FROM marts.vw_account_monthly_mrr
),
acct_latest AS (
    SELECT
        a.customer_sk,
        a.ending_mrr_usd AS current_mrr_usd,
        a.ending_paid_subs_count AS current_active_paid_subs,
        a.active_paid_seats AS current_paid_seats
    FROM marts.vw_account_monthly_mrr a
    JOIN latest_month lm ON a.snapshot_month_key = lm.max_month_key
)
SELECT
    c.industry,
    c.country,
    COALESCE(p.plan_tier, 'Unknown') AS initial_plan_tier,
    ch.channel_code,
    COUNT(*) AS total_accounts,
    COUNT(*) FILTER (WHERE al.current_mrr_usd > 0) AS active_paying_accounts,
    SUM(COALESCE(al.current_paid_seats, 0)) AS total_active_paid_seats,
    SUM(COALESCE(al.current_mrr_usd, 0))::NUMERIC(14, 2) AS total_current_mrr_usd,
    ROUND(
        SUM(COALESCE(al.current_mrr_usd, 0)) / NULLIF(COUNT(*) FILTER (WHERE al.current_mrr_usd > 0), 0),
        2
    ) AS arpc_usd,
    COUNT(*) FILTER (WHERE c.raw_account_churn_flag) AS raw_account_churn_flagged,
    COUNT(*) FILTER (WHERE c.has_churned_subscription_flag) AS accounts_with_churned_sub,
    COUNT(*) FILTER (WHERE c.has_churn_event_flag) AS accounts_with_churn_event
FROM marts.dim_customer c
JOIN marts.dim_channel ch ON ch.channel_sk = c.channel_sk
LEFT JOIN marts.dim_plan p ON p.plan_sk = c.initial_plan_sk
LEFT JOIN acct_latest al ON al.customer_sk = c.customer_sk
GROUP BY c.industry, c.country, COALESCE(p.plan_tier, 'Unknown'), ch.channel_code
ORDER BY total_current_mrr_usd DESC;
