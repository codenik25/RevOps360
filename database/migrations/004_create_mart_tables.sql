-- ============================================================================
-- Migration 004: Create Marts Star-Schema Tables
-- Schema: marts
-- Aligned with database/schema/database_design.md
-- ============================================================================

-- Dimensions
CREATE TABLE IF NOT EXISTS marts.dim_date (
    date_key          INTEGER PRIMARY KEY,
    full_date         DATE NOT NULL UNIQUE,
    year_num          SMALLINT NOT NULL,
    quarter_num       SMALLINT NOT NULL,
    year_quarter      VARCHAR(7) NOT NULL,
    month_num         SMALLINT NOT NULL,
    month_name        VARCHAR(15) NOT NULL,
    year_month        VARCHAR(7) NOT NULL,
    month_start_date  DATE NOT NULL,
    month_end_date    DATE NOT NULL,
    is_month_end      BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS marts.dim_channel (
    channel_sk       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel_code     VARCHAR(30) NOT NULL UNIQUE,
    channel_group    VARCHAR(30) NOT NULL,
    is_paid_channel  BOOLEAN NULL
);

CREATE TABLE IF NOT EXISTS marts.dim_plan (
    plan_sk                  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    plan_tier                VARCHAR(30) NOT NULL,
    billing_frequency        VARCHAR(20) NOT NULL,
    is_trial_plan            BOOLEAN NOT NULL,
    unit_price_per_seat_usd  NUMERIC(10, 2) NOT NULL CHECK (unit_price_per_seat_usd >= 0),
    tier_rank                SMALLINT NOT NULL,
    CONSTRAINT uq_dim_plan_combo UNIQUE (plan_tier, billing_frequency, is_trial_plan)
);

CREATE TABLE IF NOT EXISTS marts.dim_customer (
    customer_sk                      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id                       VARCHAR(20) NOT NULL UNIQUE,
    account_name                     VARCHAR(100) NOT NULL,
    industry                         VARCHAR(50) NOT NULL,
    country                          VARCHAR(10) NOT NULL,
    signup_date                      DATE NOT NULL,
    signup_month_key                 INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    channel_sk                       INTEGER NOT NULL REFERENCES marts.dim_channel(channel_sk),
    initial_plan_sk                  INTEGER NULL REFERENCES marts.dim_plan(plan_sk),
    account_seats                    INTEGER NOT NULL CHECK (account_seats > 0),
    initial_is_trial                 BOOLEAN NOT NULL,
    raw_account_churn_flag           BOOLEAN NOT NULL,
    has_churned_subscription_flag    BOOLEAN NOT NULL,
    has_churn_event_flag             BOOLEAN NOT NULL,
    dq_churn_indicator_conflict_flag BOOLEAN NOT NULL
);

-- Available Fact Tables (from SRC-001 to SRC-005)
CREATE TABLE IF NOT EXISTS marts.fact_subscription_monthly (
    sub_month_sk                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    snapshot_month_key           INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    subscription_id              VARCHAR(20) NOT NULL,
    customer_sk                  INTEGER NOT NULL REFERENCES marts.dim_customer(customer_sk),
    plan_sk                      INTEGER NOT NULL REFERENCES marts.dim_plan(plan_sk),
    channel_sk                   INTEGER NOT NULL REFERENCES marts.dim_channel(channel_sk),
    start_date                   DATE NOT NULL,
    end_date                     DATE NULL,
    seats                        INTEGER NOT NULL CHECK (seats > 0),
    contracted_mrr_usd           NUMERIC(12, 2) NOT NULL CHECK (contracted_mrr_usd >= 0),
    mrr_amount_usd               NUMERIC(12, 2) NOT NULL CHECK (mrr_amount_usd >= 0),
    opening_mrr_usd              NUMERIC(12, 2) NOT NULL CHECK (opening_mrr_usd >= 0),
    arr_amount_usd               NUMERIC(14, 2) NOT NULL CHECK (arr_amount_usd >= 0),
    is_trial                     BOOLEAN NOT NULL,
    auto_renew_flag              BOOLEAN NOT NULL,
    is_active_at_month_end       BOOLEAN NOT NULL,
    churned_in_month_flag        BOOLEAN NOT NULL,
    dq_conflicting_movement_flag BOOLEAN NOT NULL,
    CONSTRAINT uq_fact_sub_month UNIQUE (subscription_id, snapshot_month_key)
);

CREATE TABLE IF NOT EXISTS marts.fact_support_ticket (
    ticket_sk                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id                    VARCHAR(20) NOT NULL UNIQUE,
    customer_sk                  INTEGER NOT NULL REFERENCES marts.dim_customer(customer_sk),
    submitted_date_key           INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    closed_date_key              INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    submitted_at                 DATE NOT NULL,
    closed_at                    TIMESTAMP NOT NULL,
    priority                     VARCHAR(20) NOT NULL,
    resolution_time_hours        INTEGER NOT NULL CHECK (resolution_time_hours > 0),
    first_response_time_minutes  INTEGER NOT NULL CHECK (first_response_time_minutes > 0),
    satisfaction_score           SMALLINT NULL CHECK (satisfaction_score IS NULL OR satisfaction_score BETWEEN 1 AND 5),
    escalation_flag              BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS marts.fact_churn_event (
    churn_event_sk            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    churn_event_id            VARCHAR(20) NOT NULL UNIQUE,
    customer_sk               INTEGER NOT NULL REFERENCES marts.dim_customer(customer_sk),
    churn_date_key            INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    reason_code               VARCHAR(30) NOT NULL,
    refund_amount_usd         NUMERIC(12, 2) NOT NULL CHECK (refund_amount_usd >= 0),
    preceding_upgrade_flag    BOOLEAN NOT NULL,
    preceding_downgrade_flag  BOOLEAN NOT NULL,
    is_reactivation           BOOLEAN NOT NULL,
    feedback_text             TEXT NULL
);

CREATE TABLE IF NOT EXISTS marts.fact_feature_usage_daily (
    usage_sk                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_usage_id            VARCHAR(20) NOT NULL,
    subscription_id            VARCHAR(20) NOT NULL,
    customer_sk                INTEGER NOT NULL REFERENCES marts.dim_customer(customer_sk),
    plan_sk                    INTEGER NOT NULL REFERENCES marts.dim_plan(plan_sk),
    usage_date_key             INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    feature_name               VARCHAR(50) NOT NULL,
    usage_count                INTEGER NOT NULL CHECK (usage_count >= 0),
    usage_duration_secs        INTEGER NOT NULL CHECK (usage_duration_secs >= 0),
    error_count                INTEGER NOT NULL CHECK (error_count >= 0),
    is_beta_feature            BOOLEAN NOT NULL,
    is_within_sub_window       BOOLEAN NOT NULL,
    dq_usage_window_status     VARCHAR(20) NOT NULL,
    dq_duplicate_usage_id_flag BOOLEAN NOT NULL
);

-- Schema-Reserved Pending Fact Tables (SRC-006, SRC-008, SRC-009 Pending)
CREATE TABLE IF NOT EXISTS marts.fact_invoice (
    invoice_sk          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_id          VARCHAR(30) NOT NULL UNIQUE,
    customer_sk         INTEGER NOT NULL REFERENCES marts.dim_customer(customer_sk),
    plan_sk             INTEGER NULL REFERENCES marts.dim_plan(plan_sk),
    invoice_date_key    INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    due_date_key        INTEGER NULL REFERENCES marts.dim_date(date_key),
    subscription_id     VARCHAR(20) NULL,
    invoice_amount_usd  NUMERIC(12, 2) NOT NULL,
    tax_amount_usd      NUMERIC(12, 2) NOT NULL DEFAULT 0,
    discount_amount_usd NUMERIC(12, 2) NOT NULL DEFAULT 0,
    invoice_status      VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS marts.fact_campaign_daily (
    campaign_daily_sk  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    campaign_date_key  INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    channel_sk         INTEGER NOT NULL REFERENCES marts.dim_channel(channel_sk),
    campaign_id        VARCHAR(40) NOT NULL,
    campaign_name      VARCHAR(150) NOT NULL,
    spend_usd          NUMERIC(12, 2) NOT NULL,
    impressions        INTEGER NOT NULL DEFAULT 0,
    clicks             INTEGER NOT NULL DEFAULT 0,
    leads_generated    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS marts.fact_opportunity (
    opportunity_sk    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    opportunity_id    VARCHAR(30) NOT NULL UNIQUE,
    customer_sk       INTEGER NULL REFERENCES marts.dim_customer(customer_sk),
    channel_sk        INTEGER NOT NULL REFERENCES marts.dim_channel(channel_sk),
    proposed_plan_sk  INTEGER NULL REFERENCES marts.dim_plan(plan_sk),
    created_date_key  INTEGER NOT NULL REFERENCES marts.dim_date(date_key),
    close_date_key    INTEGER NULL REFERENCES marts.dim_date(date_key),
    stage_name        VARCHAR(40) NOT NULL,
    expected_arr_usd  NUMERIC(14, 2) NOT NULL,
    is_closed         BOOLEAN NOT NULL,
    is_won            BOOLEAN NOT NULL,
    sales_cycle_days  INTEGER NULL
);
