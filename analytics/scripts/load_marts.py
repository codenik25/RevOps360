"""Load conformed marts.* star-schema dimensions and facts from staging.*."""

from __future__ import annotations

import logging

from analytics.scripts.config import get_psycopg_connection

logger = logging.getLogger("revops360.etl.load_marts")


def load_mart_tables() -> dict[str, int]:
    """Populate marts.* dimension and fact tables deterministically from staging.*."""
    counts: dict[str, int] = {}

    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                TRUNCATE TABLE
                    marts.fact_opportunity,
                    marts.fact_campaign_daily,
                    marts.fact_invoice,
                    marts.fact_feature_usage_daily,
                    marts.fact_churn_event,
                    marts.fact_support_ticket,
                    marts.fact_subscription_monthly,
                    marts.dim_customer,
                    marts.dim_plan,
                    marts.dim_channel,
                    marts.dim_date
                RESTART IDENTITY CASCADE;
                """
            )

            # 1. dim_date (2023-01-01 to 2026-12-31)
            cur.execute(
                """
                INSERT INTO marts.dim_date (
                    date_key, full_date, year_num, quarter_num, year_quarter,
                    month_num, month_name, year_month, month_start_date,
                    month_end_date, is_month_end
                )
                SELECT
                    TO_CHAR(d, 'YYYYMMDD')::INTEGER AS date_key,
                    d::DATE AS full_date,
                    EXTRACT(YEAR FROM d)::SMALLINT AS year_num,
                    EXTRACT(QUARTER FROM d)::SMALLINT AS quarter_num,
                    TO_CHAR(d, 'YYYY') || '-Q' || EXTRACT(QUARTER FROM d)::TEXT AS year_quarter,
                    EXTRACT(MONTH FROM d)::SMALLINT AS month_num,
                    TRIM(TO_CHAR(d, 'Month')) AS month_name,
                    TO_CHAR(d, 'YYYY-MM') AS year_month,
                    DATE_TRUNC('month', d)::DATE AS month_start_date,
                    (DATE_TRUNC('month', d) + INTERVAL '1 month - 1 day')::DATE AS month_end_date,
                    (d::DATE = (DATE_TRUNC('month', d) + INTERVAL '1 month - 1 day')::DATE) AS is_month_end
                FROM generate_series('2023-01-01'::DATE, '2026-12-31'::DATE, INTERVAL '1 day') AS gs(d)
                ORDER BY d;
                """
            )

            # 2. dim_channel
            cur.execute(
                """
                INSERT INTO marts.dim_channel (channel_code, channel_group, is_paid_channel)
                SELECT DISTINCT
                    referral_source AS channel_code,
                    CASE referral_source
                        WHEN 'organic' THEN 'Inbound'
                        WHEN 'ads'     THEN 'Paid Media'
                        WHEN 'event'   THEN 'Field/Events'
                        WHEN 'partner' THEN 'Partnerships'
                        ELSE 'Other'
                    END AS channel_group,
                    CASE referral_source
                        WHEN 'ads'     THEN TRUE
                        WHEN 'event'   THEN TRUE
                        WHEN 'organic' THEN FALSE
                        ELSE NULL
                    END AS is_paid_channel
                FROM staging.stg_accounts
                ORDER BY referral_source;
                """
            )

            # 3. dim_plan (subscriptions combos + 'unknown' billing_frequency for account initial plan lookup)
            cur.execute(
                """
                INSERT INTO marts.dim_plan (
                    plan_tier, billing_frequency, is_trial_plan, unit_price_per_seat_usd, tier_rank
                )
                SELECT DISTINCT
                    plan_tier,
                    billing_frequency,
                    is_trial AS is_trial_plan,
                    CASE
                        WHEN is_trial THEN 0.00
                        WHEN plan_tier = 'Basic' THEN 19.00
                        WHEN plan_tier = 'Pro' THEN 49.00
                        WHEN plan_tier = 'Enterprise' THEN 199.00
                        ELSE 0.00
                    END AS unit_price_per_seat_usd,
                    CASE plan_tier
                        WHEN 'Basic' THEN 1
                        WHEN 'Pro' THEN 2
                        WHEN 'Enterprise' THEN 3
                        ELSE 0
                    END AS tier_rank
                FROM staging.stg_subscriptions
                UNION
                SELECT DISTINCT
                    plan_tier,
                    'unknown' AS billing_frequency,
                    is_trial AS is_trial_plan,
                    CASE
                        WHEN is_trial THEN 0.00
                        WHEN plan_tier = 'Basic' THEN 19.00
                        WHEN plan_tier = 'Pro' THEN 49.00
                        WHEN plan_tier = 'Enterprise' THEN 199.00
                        ELSE 0.00
                    END AS unit_price_per_seat_usd,
                    CASE plan_tier
                        WHEN 'Basic' THEN 1
                        WHEN 'Pro' THEN 2
                        WHEN 'Enterprise' THEN 3
                        ELSE 0
                    END AS tier_rank
                FROM staging.stg_accounts
                ORDER BY tier_rank, billing_frequency, is_trial_plan;
                """
            )

            # 4. dim_customer
            cur.execute(
                """
                INSERT INTO marts.dim_customer (
                    account_id, account_name, industry, country, signup_date,
                    signup_month_key, channel_sk, initial_plan_sk, account_seats,
                    initial_is_trial, raw_account_churn_flag,
                    has_churned_subscription_flag, has_churn_event_flag,
                    dq_churn_indicator_conflict_flag
                )
                SELECT
                    a.account_id,
                    a.account_name,
                    a.industry,
                    a.country,
                    a.signup_date,
                    TO_CHAR(DATE_TRUNC('month', a.signup_date), 'YYYYMMDD')::INTEGER AS signup_month_key,
                    ch.channel_sk,
                    p.plan_sk AS initial_plan_sk,
                    a.seats AS account_seats,
                    a.is_trial AS initial_is_trial,
                    a.raw_account_churn_flag,
                    a.has_churned_subscription_flag,
                    a.has_churn_event_flag,
                    a.dq_churn_indicator_conflict_flag
                FROM staging.stg_accounts a
                JOIN marts.dim_channel ch
                  ON ch.channel_code = a.referral_source
                LEFT JOIN marts.dim_plan p
                  ON p.plan_tier = a.plan_tier
                 AND p.billing_frequency = 'unknown'
                 AND p.is_trial_plan = a.is_trial
                ORDER BY a.account_id;
                """
            )

            # 5. fact_subscription_monthly
            cur.execute(
                """
                INSERT INTO marts.fact_subscription_monthly (
                    snapshot_month_key, subscription_id, customer_sk, plan_sk, channel_sk,
                    start_date, end_date, seats, contracted_mrr_usd, mrr_amount_usd,
                    opening_mrr_usd, arr_amount_usd, is_trial, auto_renew_flag,
                    is_active_at_month_end, churned_in_month_flag, dq_conflicting_movement_flag
                )
                SELECT
                    TO_CHAR(sm.snapshot_month_end, 'YYYYMMDD')::INTEGER AS snapshot_month_key,
                    sm.subscription_id,
                    c.customer_sk,
                    p.plan_sk,
                    c.channel_sk,
                    sm.start_date,
                    sm.end_date,
                    sm.seats,
                    sm.contracted_mrr_usd,
                    sm.mrr_amount_usd,
                    sm.opening_mrr_usd,
                    sm.arr_amount_usd,
                    sm.is_trial,
                    sm.auto_renew_flag,
                    sm.is_active_at_month_end,
                    sm.churned_in_month_flag,
                    sm.dq_conflicting_movement_flag
                FROM staging.stg_subscription_monthly sm
                JOIN marts.dim_customer c
                  ON c.account_id = sm.account_id
                JOIN marts.dim_plan p
                  ON p.plan_tier = sm.plan_tier
                 AND p.billing_frequency = sm.billing_frequency
                 AND p.is_trial_plan = sm.is_trial
                ORDER BY sm.snapshot_month_end, sm.subscription_id;
                """
            )

            # 6. fact_support_ticket
            cur.execute(
                """
                INSERT INTO marts.fact_support_ticket (
                    ticket_id, customer_sk, submitted_date_key, closed_date_key,
                    submitted_at, closed_at, priority, resolution_time_hours,
                    first_response_time_minutes, satisfaction_score, escalation_flag
                )
                SELECT
                    t.ticket_id,
                    c.customer_sk,
                    TO_CHAR(t.submitted_at, 'YYYYMMDD')::INTEGER AS submitted_date_key,
                    TO_CHAR(t.closed_at::DATE, 'YYYYMMDD')::INTEGER AS closed_date_key,
                    t.submitted_at,
                    t.closed_at,
                    t.priority,
                    t.resolution_time_hours,
                    t.first_response_time_minutes,
                    t.satisfaction_score,
                    t.escalation_flag
                FROM staging.stg_support_tickets t
                JOIN marts.dim_customer c
                  ON c.account_id = t.account_id
                ORDER BY t.submitted_at, t.ticket_id;
                """
            )

            # 7. fact_churn_event
            cur.execute(
                """
                INSERT INTO marts.fact_churn_event (
                    churn_event_id, customer_sk, churn_date_key, reason_code,
                    refund_amount_usd, preceding_upgrade_flag, preceding_downgrade_flag,
                    is_reactivation, feedback_text
                )
                SELECT
                    ce.churn_event_id,
                    c.customer_sk,
                    TO_CHAR(ce.churn_date, 'YYYYMMDD')::INTEGER AS churn_date_key,
                    ce.reason_code,
                    ce.refund_amount_usd,
                    ce.preceding_upgrade_flag,
                    ce.preceding_downgrade_flag,
                    ce.is_reactivation,
                    ce.feedback_text
                FROM staging.stg_churn_events ce
                JOIN marts.dim_customer c
                  ON c.account_id = ce.account_id
                ORDER BY ce.churn_date, ce.churn_event_id;
                """
            )

            # 8. fact_feature_usage_daily
            cur.execute(
                """
                INSERT INTO marts.fact_feature_usage_daily (
                    source_usage_id, subscription_id, customer_sk, plan_sk,
                    usage_date_key, feature_name, usage_count, usage_duration_secs,
                    error_count, is_beta_feature, is_within_sub_window,
                    dq_usage_window_status, dq_duplicate_usage_id_flag
                )
                SELECT
                    u.source_usage_id,
                    u.subscription_id,
                    c.customer_sk,
                    p.plan_sk,
                    TO_CHAR(u.usage_date, 'YYYYMMDD')::INTEGER AS usage_date_key,
                    u.feature_name,
                    u.usage_count,
                    u.usage_duration_secs,
                    u.error_count,
                    u.is_beta_feature,
                    u.is_within_sub_window,
                    u.dq_usage_window_status,
                    u.dq_duplicate_usage_id_flag
                FROM staging.stg_feature_usage u
                JOIN staging.stg_subscriptions s
                  ON s.subscription_id = u.subscription_id
                JOIN marts.dim_customer c
                  ON c.account_id = u.account_id
                JOIN marts.dim_plan p
                  ON p.plan_tier = s.plan_tier
                 AND p.billing_frequency = s.billing_frequency
                 AND p.is_trial_plan = s.is_trial
                ORDER BY u.usage_sk;
                """
            )

            mart_tables = [
                "marts.dim_date",
                "marts.dim_channel",
                "marts.dim_plan",
                "marts.dim_customer",
                "marts.fact_subscription_monthly",
                "marts.fact_support_ticket",
                "marts.fact_churn_event",
                "marts.fact_feature_usage_daily",
                "marts.fact_invoice",
                "marts.fact_campaign_daily",
                "marts.fact_opportunity",
            ]
            for tbl in mart_tables:
                cur.execute(f"SELECT COUNT(*) FROM {tbl};")
                counts[tbl] = int(cur.fetchone()[0])

        conn.commit()

    for tbl, cnt in counts.items():
        logger.info("Mart table %s row count: %d", tbl, cnt)
    return counts
