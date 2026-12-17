-- ============================================================================
-- Migration 005: Create Analytical Indexes
-- ============================================================================

-- Staging Indexes
CREATE INDEX IF NOT EXISTS idx_stg_subs_account ON staging.stg_subscriptions (account_id);
CREATE INDEX IF NOT EXISTS idx_stg_sub_month_cust ON staging.stg_subscription_monthly (account_id, snapshot_month_end);
CREATE INDEX IF NOT EXISTS idx_stg_usage_sub ON staging.stg_feature_usage (subscription_id);
CREATE INDEX IF NOT EXISTS idx_stg_usage_src_id ON staging.stg_feature_usage (source_usage_id);
CREATE INDEX IF NOT EXISTS idx_stg_tickets_acct ON staging.stg_support_tickets (account_id);
CREATE INDEX IF NOT EXISTS idx_stg_churn_acct ON staging.stg_churn_events (account_id);

-- Marts Indexes
CREATE INDEX IF NOT EXISTS idx_dim_date_ym ON marts.dim_date (year_month, is_month_end);
CREATE INDEX IF NOT EXISTS idx_dim_cust_signup ON marts.dim_customer (signup_month_key);
CREATE INDEX IF NOT EXISTS idx_fsm_month_cust ON marts.fact_subscription_monthly (snapshot_month_key, customer_sk);
CREATE INDEX IF NOT EXISTS idx_fsm_plan_active ON marts.fact_subscription_monthly (plan_sk, is_active_at_month_end);
CREATE INDEX IF NOT EXISTS idx_fst_cust_date ON marts.fact_support_ticket (customer_sk, submitted_date_key);
CREATE INDEX IF NOT EXISTS idx_fce_cust_date ON marts.fact_churn_event (customer_sk, churn_date_key);
CREATE INDEX IF NOT EXISTS idx_ffu_cust_date ON marts.fact_feature_usage_daily (customer_sk, usage_date_key);
CREATE INDEX IF NOT EXISTS idx_ffu_sub ON marts.fact_feature_usage_daily (subscription_id);
