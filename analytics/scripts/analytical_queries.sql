-- ============================================================================
-- RevOps360 — Governed Analytical SQL Queries (Q01 - Q22)
-- Organized by: Revenue, Customer, Retention, Support, Product Usage
-- All queries read strictly from governed marts.* tables and views.
-- ============================================================================

-- [Q01] Monthly Recurring Revenue (MRR), ARR & ARPC Trend (KPI-001, KPI-002, KPI-008)
SELECT
    year_month,
    active_paying_accounts,
    active_paid_subscriptions,
    active_trial_subscriptions,
    mrr_usd,
    arr_usd,
    arpc_usd
FROM marts.vw_mrr_monthly
ORDER BY snapshot_month_end;

-- [Q02] Month-over-Month & 3-Month Rolling MRR Growth Rate (KPI-003)
SELECT
    year_month,
    opening_mrr_usd,
    ending_mrr_usd,
    net_new_mrr_usd,
    mom_mrr_growth_pct,
    rolling_3m_avg_growth_pct
FROM marts.vw_revenue_growth_monthly
ORDER BY snapshot_month_end;

-- [Q03] Monthly MRR Waterfall Decomposition (KPI-015 & Movements)
SELECT
    year_month,
    opening_mrr_usd,
    new_mrr_usd,
    expansion_mrr_usd,
    reactivated_mrr_usd,
    contraction_mrr_usd,
    account_churned_mrr_usd,
    cancelled_sub_mrr_usd,
    ending_mrr_usd,
    net_new_mrr_usd
FROM marts.vw_expansion_contraction_monthly
ORDER BY snapshot_month_end;

-- [Q04] Latest Month Revenue & Subscription Mix by Plan Tier and Billing Frequency
SELECT
    year_month,
    plan_tier,
    billing_frequency,
    active_paying_accounts,
    active_paid_subscriptions,
    active_trial_subscriptions,
    active_paid_seats,
    mrr_usd,
    arr_usd,
    mrr_share_pct
FROM marts.vw_revenue_by_plan
WHERE snapshot_month_end = (SELECT MAX(snapshot_month_end) FROM marts.vw_revenue_by_plan)
ORDER BY mrr_usd DESC;

-- [Q05] Latest Month Revenue, ARPC & Market Share by Country
SELECT
    year_month,
    country,
    active_paying_accounts,
    active_paid_subscriptions,
    mrr_usd,
    arr_usd,
    arpc_usd,
    mrr_share_pct
FROM marts.vw_revenue_by_region
WHERE snapshot_month_end = (SELECT MAX(snapshot_month_end) FROM marts.vw_revenue_by_region)
ORDER BY mrr_usd DESC;

-- [Q06] Quarterly ARR Run-Rate & QoQ ARR Expansion
SELECT
    year_quarter,
    MAX(arr_usd) AS quarter_end_arr_usd,
    SUM(mom_net_new_arr_usd) AS quarterly_net_new_arr_usd,
    MAX(qoq_arr_growth_pct) FILTER (WHERE snapshot_month_end IN (
        SELECT MAX(snapshot_month_end) FROM marts.vw_arr_trends GROUP BY year_quarter
    )) AS qoq_arr_growth_pct
FROM marts.vw_arr_trends
GROUP BY year_quarter
ORDER BY year_quarter;

-- [Q07] Customer Acquisition & Trial-to-Paid Proxy by Channel (Cumulative)
SELECT
    channel_code,
    channel_group,
    SUM(total_signups) AS total_signups,
    SUM(trial_signups) AS trial_signups,
    SUM(trial_signups_converted_to_paid) AS trial_signups_converted_to_paid,
    ROUND(
        SUM(trial_signups_converted_to_paid)::NUMERIC / NULLIF(SUM(trial_signups), 0) * 100.0,
        2
    ) AS trial_to_paid_proxy_pct,
    SUM(new_paying_accounts) AS new_paying_accounts,
    SUM(new_paid_mrr_usd) AS total_new_paid_mrr_usd
FROM marts.vw_customer_acquisition_monthly
GROUP BY channel_code, channel_group
ORDER BY total_new_paid_mrr_usd DESC;

-- [Q08] Gross Revenue CLV & Realized Cumulative MRR by Segment (KPI-007)
SELECT
    segment_type,
    segment_value,
    latest_paying_accounts,
    latest_mrr_usd,
    latest_arpc_usd,
    avg_monthly_logo_churn_pct,
    gross_revenue_clv_logo_usd,
    avg_monthly_sub_churn_pct,
    sub_churn_implied_clv_usd,
    avg_realized_cumulative_mrr_usd
FROM marts.vw_customer_lifetime_value
ORDER BY segment_type, latest_mrr_usd DESC;

-- [Q09] Industry & Channel Customer Segmentation Rollup
SELECT
    industry,
    channel_code,
    SUM(total_accounts) AS total_accounts,
    SUM(active_paying_accounts) AS active_paying_accounts,
    SUM(total_active_paid_seats) AS total_active_paid_seats,
    SUM(total_current_mrr_usd) AS total_current_mrr_usd,
    ROUND(
        SUM(total_current_mrr_usd) / NULLIF(SUM(active_paying_accounts), 0),
        2
    ) AS arpc_usd
FROM marts.vw_customer_segmentation
GROUP BY industry, channel_code
ORDER BY total_current_mrr_usd DESC;

-- [Q10] Top 15 Revenue Accounts & Multi-Subscription Concentration
SELECT
    account_id,
    account_name,
    industry,
    country,
    channel_code,
    current_active_paid_subs,
    current_paid_seats,
    current_mrr_usd,
    current_arr_usd,
    ROUND(current_mrr_usd / NULLIF(SUM(current_mrr_usd) OVER (), 0) * 100.0, 2) AS pct_of_total_mrr
FROM marts.vw_customer_health_360
ORDER BY current_mrr_usd DESC
LIMIT 15;

-- [Q11] Monthly Customer Logo Churn vs. Subscription Churn Reconciliation (KPI-004)
SELECT
    year_month,
    opening_paying_accounts,
    churned_paying_accounts,
    customer_churn_rate_pct,
    opening_accounts_with_sub_churn,
    opening_paid_subscriptions,
    churned_from_opening_paid_subs,
    subscription_churn_rate_pct,
    churn_events_logged,
    refund_amount_usd
FROM marts.vw_customer_churn_monthly
ORDER BY snapshot_month_end;

-- [Q12] Monthly Customer & Subscription Retention Rates (KPI-005)
SELECT
    year_month,
    opening_paying_accounts,
    retained_opening_accounts,
    customer_retention_rate_pct,
    opening_paid_subscriptions,
    subscription_retention_rate_pct
FROM marts.vw_customer_retention_monthly
ORDER BY snapshot_month_end;

-- [Q13] Net Revenue Retention (NRR) vs. Gross Revenue Retention (GRR) Trend (KPI-009, KPI-010)
SELECT
    nrr.year_month,
    nrr.opening_paying_accounts,
    nrr.opening_mrr_usd,
    nrr.cohort_expansion_mrr_usd,
    nrr.cohort_contraction_mrr_usd,
    nrr.cohort_churned_mrr_usd,
    nrr.nrr_pct,
    grr.grr_pct,
    (nrr.nrr_pct - grr.grr_pct) AS expansion_lift_pct_pts
FROM marts.vw_net_revenue_retention_monthly nrr
JOIN marts.vw_gross_revenue_retention_monthly grr
  ON grr.snapshot_month_key = nrr.snapshot_month_key
ORDER BY nrr.snapshot_month_end;

-- [Q14] Cohort Retention & Net Dollar Retention at M+0, M+3, M+6, M+12
SELECT
    cohort_year_month,
    MAX(cohort_paying_accounts) AS cohort_size,
    MAX(logo_retention_pct) FILTER (WHERE months_since_first_paid = 0) AS m0_logo_pct,
    MAX(logo_retention_pct) FILTER (WHERE months_since_first_paid = 3) AS m3_logo_pct,
    MAX(logo_retention_pct) FILTER (WHERE months_since_first_paid = 6) AS m6_logo_pct,
    MAX(logo_retention_pct) FILTER (WHERE months_since_first_paid = 12) AS m12_logo_pct,
    MAX(cohort_nrr_pct) FILTER (WHERE months_since_first_paid = 3) AS m3_nrr_pct,
    MAX(cohort_nrr_pct) FILTER (WHERE months_since_first_paid = 6) AS m6_nrr_pct,
    MAX(cohort_nrr_pct) FILTER (WHERE months_since_first_paid = 12) AS m12_nrr_pct
FROM marts.vw_cohort_retention_matrix
GROUP BY cohort_year_month
ORDER BY cohort_year_month;

-- [Q15] Churn Event Reasons, Refunds & DQ-003 Cross-Indicator Audit
SELECT
    ce.reason_code,
    COUNT(*) AS churn_event_count,
    COUNT(DISTINCT ce.customer_sk) AS distinct_accounts,
    SUM(ce.refund_amount_usd) AS total_refund_usd,
    ROUND(AVG(ce.refund_amount_usd), 2) AS avg_refund_usd,
    COUNT(*) FILTER (WHERE ce.is_reactivation) AS reactivation_events,
    COUNT(*) FILTER (WHERE ce.feedback_text IS NULL) AS missing_feedback_count
FROM marts.fact_churn_event ce
GROUP BY ce.reason_code
ORDER BY churn_event_count DESC;

-- [Q16] Support Ticket Volume, SLA Performance, Escalations & CSAT by Priority
SELECT
    priority,
    SUM(total_tickets) AS total_tickets,
    SUM(escalated_tickets) AS escalated_tickets,
    ROUND(SUM(escalated_tickets)::NUMERIC / NULLIF(SUM(total_tickets), 0) * 100.0, 2) AS escalation_rate_pct,
    ROUND(SUM(avg_first_response_minutes * total_tickets) / NULLIF(SUM(total_tickets), 0), 2) AS weighted_first_resp_min,
    ROUND(SUM(avg_resolution_hours * total_tickets) / NULLIF(SUM(total_tickets), 0), 2) AS weighted_resolution_hrs,
    SUM(csat_rated_tickets) AS csat_rated_tickets,
    ROUND(SUM(csat_rated_tickets)::NUMERIC / NULLIF(SUM(total_tickets), 0) * 100.0, 2) AS csat_response_rate_pct,
    ROUND(SUM(avg_satisfaction_score * csat_rated_tickets) / NULLIF(SUM(csat_rated_tickets), 0), 2) AS weighted_avg_csat
FROM marts.vw_support_ticket_analysis
GROUP BY priority
ORDER BY total_tickets DESC;

-- [Q17] Support Ticket Burden & SLA Metrics by Customer Industry
SELECT
    c.industry,
    COUNT(DISTINCT c.customer_sk) AS total_accounts,
    COUNT(t.ticket_sk) AS total_tickets,
    ROUND(COUNT(t.ticket_sk)::NUMERIC / NULLIF(COUNT(DISTINCT c.customer_sk), 0), 2) AS tickets_per_account,
    COUNT(*) FILTER (WHERE t.escalation_flag) AS escalated_tickets,
    ROUND(AVG(t.resolution_time_hours), 2) AS avg_resolution_hours,
    COUNT(t.satisfaction_score) AS csat_rated_tickets,
    ROUND(AVG(t.satisfaction_score), 2) AS avg_satisfaction_score
FROM marts.dim_customer c
LEFT JOIN marts.fact_support_ticket t ON t.customer_sk = c.customer_sk
GROUP BY c.industry
ORDER BY tickets_per_account DESC;

-- [Q18] Support Burden Comparison: Accounts With vs. Without Churned Subscriptions
SELECT
    has_churned_subscription_flag,
    COUNT(*) AS account_count,
    ROUND(AVG(total_tickets), 2) AS avg_tickets_per_account,
    ROUND(AVG(high_urgent_tickets), 2) AS avg_high_urgent_tickets,
    ROUND(AVG(escalated_tickets), 2) AS avg_escalated_tickets,
    ROUND(AVG(avg_resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(avg_satisfaction_score), 2) AS avg_csat_score
FROM marts.vw_customer_health_360
GROUP BY has_churned_subscription_flag
ORDER BY has_churned_subscription_flag;

-- [Q19] Top 15 Features by Usage Count and Error Rate (DQ-001 & DQ-002 Transparent)
SELECT
    feature_name,
    is_beta_feature,
    total_usage_events,
    in_window_events,
    out_of_window_events,
    distinct_accounts,
    total_usage_count,
    total_usage_hours,
    total_error_count,
    error_rate_per_100_uses
FROM marts.vw_feature_usage_analysis
ORDER BY total_usage_count DESC
LIMIT 15;

-- [Q20] Beta vs. Standard Feature Adoption and Reliability Comparison
SELECT
    is_beta_feature,
    COUNT(*) AS feature_count,
    SUM(total_usage_events) AS total_events,
    SUM(total_usage_count) AS total_usage_count,
    SUM(total_usage_hours) AS total_usage_hours,
    SUM(total_error_count) AS total_errors,
    ROUND(SUM(total_error_count)::NUMERIC / NULLIF(SUM(total_usage_count), 0) * 100.0, 2) AS error_rate_per_100_uses
FROM marts.vw_feature_usage_analysis
GROUP BY is_beta_feature
ORDER BY is_beta_feature;

-- [Q21] DQ-002 Telemetry Window Audit: In-Window vs. Out-of-Window Sensitivity
SELECT
    dq_usage_window_status,
    is_within_sub_window,
    COUNT(*) AS event_rows,
    ROUND(COUNT(*)::NUMERIC / NULLIF(SUM(COUNT(*)) OVER (), 0) * 100.0, 2) AS pct_of_events,
    SUM(usage_count) AS total_usage_count,
    SUM(error_count) AS total_error_count
FROM marts.fact_feature_usage_daily
GROUP BY dq_usage_window_status, is_within_sub_window
ORDER BY event_rows DESC;

-- [Q22] Product Engagement & Error Exposure vs. Subscription Churn History
SELECT
    has_churned_subscription_flag,
    COUNT(*) AS account_count,
    ROUND(AVG(distinct_features_used), 2) AS avg_distinct_features,
    ROUND(AVG(total_usage_count), 2) AS avg_total_usage_count,
    ROUND(AVG(total_error_count), 2) AS avg_total_errors,
    ROUND(AVG(in_window_usage_events), 2) AS avg_in_window_events
FROM marts.vw_customer_health_360
GROUP BY has_churned_subscription_flag
ORDER BY has_churned_subscription_flag;
