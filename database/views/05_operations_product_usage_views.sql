-- ============================================================================
-- View Group 05: Feature Usage, Support Tickets & Customer Health 360
-- ============================================================================

-- 14. Feature Usage Analysis
-- Grain: One row per (feature_name, is_beta_feature)
-- Governance:
--   * Preserves all 25,000 events (DQ-001 & DQ-002).
--   * Explicitly separates in_window_events (5,568) vs out_of_window_events (19,432)
--     and exposes dq001_colliding_usage_id_rows (42).
CREATE OR REPLACE VIEW marts.vw_feature_usage_analysis AS
SELECT
    u.feature_name,
    u.is_beta_feature,
    COUNT(*) AS total_usage_events,
    COUNT(*) FILTER (WHERE u.is_within_sub_window) AS in_window_events,
    COUNT(*) FILTER (WHERE NOT u.is_within_sub_window) AS out_of_window_events,
    COUNT(*) FILTER (WHERE u.dq_duplicate_usage_id_flag) AS dq001_colliding_usage_id_rows,
    COUNT(DISTINCT u.customer_sk) AS distinct_accounts,
    COUNT(DISTINCT u.subscription_id) AS distinct_subscriptions,
    SUM(u.usage_count) AS total_usage_count,
    ROUND(AVG(u.usage_count), 2) AS avg_usage_count_per_event,
    ROUND(SUM(u.usage_duration_secs)::NUMERIC / 3600.0, 2) AS total_usage_hours,
    SUM(u.error_count) AS total_error_count,
    ROUND(
        SUM(u.error_count)::NUMERIC / NULLIF(SUM(u.usage_count), 0) * 100.0,
        2
    ) AS error_rate_per_100_uses
FROM marts.fact_feature_usage_daily u
GROUP BY u.feature_name, u.is_beta_feature
ORDER BY total_usage_count DESC;


-- 15. Support Ticket Analysis
-- Grain: One row per (year_month, priority)
-- Governance (DQ-005):
--   * Preserves NULL satisfaction_score; reports csat_rated_tickets & csat_response_rate_pct
--     alongside avg_satisfaction_score (observed range 3-5).
CREATE OR REPLACE VIEW marts.vw_support_ticket_analysis AS
SELECT
    d.year_month,
    t.priority,
    COUNT(*) AS total_tickets,
    COUNT(DISTINCT t.customer_sk) AS distinct_accounts,
    COUNT(*) FILTER (WHERE t.escalation_flag) AS escalated_tickets,
    ROUND(
        COUNT(*) FILTER (WHERE t.escalation_flag)::NUMERIC / NULLIF(COUNT(*), 0) * 100.0,
        2
    ) AS escalation_rate_pct,
    ROUND(AVG(t.first_response_time_minutes), 2) AS avg_first_response_minutes,
    ROUND(AVG(t.resolution_time_hours), 2) AS avg_resolution_hours,
    COUNT(t.satisfaction_score) AS csat_rated_tickets,
    ROUND(
        COUNT(t.satisfaction_score)::NUMERIC / NULLIF(COUNT(*), 0) * 100.0,
        2
    ) AS csat_response_rate_pct,
    ROUND(AVG(t.satisfaction_score), 2) AS avg_satisfaction_score
FROM marts.fact_support_ticket t
JOIN marts.dim_date d
  ON d.date_key = t.submitted_date_key
GROUP BY d.year_month, t.priority
ORDER BY d.year_month, t.priority;


-- Customer Health 360 (Account-Level Cross-Domain Summary)
-- Grain: One row per customer_sk (500 rows)
CREATE OR REPLACE VIEW marts.vw_customer_health_360 AS
WITH latest_month AS (
    SELECT MAX(snapshot_month_key) AS max_month_key
    FROM marts.vw_account_monthly_mrr
),
latest_rev AS (
    SELECT
        a.customer_sk,
        a.ending_mrr_usd AS current_mrr_usd,
        a.ending_arr_usd AS current_arr_usd,
        a.ending_paid_subs_count AS current_active_paid_subs,
        a.active_paid_seats AS current_paid_seats
    FROM marts.vw_account_monthly_mrr a
    JOIN latest_month lm ON a.snapshot_month_key = lm.max_month_key
),
sub_totals AS (
    SELECT
        customer_sk,
        COUNT(DISTINCT subscription_id) AS lifetime_subscriptions,
        COUNT(DISTINCT subscription_id) FILTER (WHERE churned_in_month_flag AND NOT is_trial) AS lifetime_churned_paid_subs
    FROM marts.fact_subscription_monthly
    GROUP BY customer_sk
),
ticket_agg AS (
    SELECT
        customer_sk,
        COUNT(*) AS total_tickets,
        COUNT(*) FILTER (WHERE priority IN ('urgent', 'high')) AS high_urgent_tickets,
        COUNT(*) FILTER (WHERE escalation_flag) AS escalated_tickets,
        ROUND(AVG(resolution_time_hours), 2) AS avg_resolution_hours,
        COUNT(satisfaction_score) AS csat_rated_tickets,
        ROUND(AVG(satisfaction_score), 2) AS avg_satisfaction_score
    FROM marts.fact_support_ticket
    GROUP BY customer_sk
),
churn_agg AS (
    SELECT
        customer_sk,
        COUNT(*) AS total_churn_events,
        SUM(refund_amount_usd)::NUMERIC(12, 2) AS total_refund_usd,
        BOOL_OR(is_reactivation) AS has_reactivation_event
    FROM marts.fact_churn_event
    GROUP BY customer_sk
),
usage_agg AS (
    SELECT
        customer_sk,
        COUNT(*) AS total_usage_events,
        COUNT(*) FILTER (WHERE is_within_sub_window) AS in_window_usage_events,
        COUNT(DISTINCT feature_name) AS distinct_features_used,
        SUM(usage_count) AS total_usage_count,
        SUM(error_count) AS total_error_count
    FROM marts.fact_feature_usage_daily
    GROUP BY customer_sk
)
SELECT
    c.customer_sk,
    c.account_id,
    c.account_name,
    c.industry,
    c.country,
    c.signup_date,
    ch.channel_code,
    COALESCE(lr.current_mrr_usd, 0.00)::NUMERIC(12, 2) AS current_mrr_usd,
    COALESCE(lr.current_arr_usd, 0.00)::NUMERIC(14, 2) AS current_arr_usd,
    COALESCE(lr.current_active_paid_subs, 0) AS current_active_paid_subs,
    COALESCE(lr.current_paid_seats, 0) AS current_paid_seats,
    COALESCE(st.lifetime_subscriptions, 0) AS lifetime_subscriptions,
    COALESCE(st.lifetime_churned_paid_subs, 0) AS lifetime_churned_paid_subs,
    c.raw_account_churn_flag,
    c.has_churned_subscription_flag,
    c.has_churn_event_flag,
    c.dq_churn_indicator_conflict_flag,
    COALESCE(ca.total_churn_events, 0) AS total_churn_events,
    COALESCE(ca.total_refund_usd, 0.00)::NUMERIC(12, 2) AS total_refund_usd,
    COALESCE(ca.has_reactivation_event, FALSE) AS has_reactivation_event,
    COALESCE(ta.total_tickets, 0) AS total_tickets,
    COALESCE(ta.high_urgent_tickets, 0) AS high_urgent_tickets,
    COALESCE(ta.escalated_tickets, 0) AS escalated_tickets,
    ta.avg_resolution_hours,
    COALESCE(ta.csat_rated_tickets, 0) AS csat_rated_tickets,
    ta.avg_satisfaction_score,
    COALESCE(ua.total_usage_events, 0) AS total_usage_events,
    COALESCE(ua.in_window_usage_events, 0) AS in_window_usage_events,
    COALESCE(ua.distinct_features_used, 0) AS distinct_features_used,
    COALESCE(ua.total_usage_count, 0) AS total_usage_count,
    COALESCE(ua.total_error_count, 0) AS total_error_count
FROM marts.dim_customer c
JOIN marts.dim_channel ch ON ch.channel_sk = c.channel_sk
LEFT JOIN latest_rev lr ON lr.customer_sk = c.customer_sk
LEFT JOIN sub_totals st ON st.customer_sk = c.customer_sk
LEFT JOIN ticket_agg ta ON ta.customer_sk = c.customer_sk
LEFT JOIN churn_agg ca ON ca.customer_sk = c.customer_sk
LEFT JOIN usage_agg ua ON ua.customer_sk = c.customer_sk
ORDER BY current_mrr_usd DESC, c.account_id;
