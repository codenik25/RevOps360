-- ============================================================================
-- Migration 003: Create Staging Layer Tables
-- Purpose: Type-cast, normalized, DQ-flagged intermediate tables.
-- ============================================================================

CREATE TABLE IF NOT EXISTS staging.stg_accounts (
    account_id                      VARCHAR(20) PRIMARY KEY,
    account_name                    VARCHAR(100) NOT NULL,
    industry                        VARCHAR(50) NOT NULL,
    country                         VARCHAR(10) NOT NULL,
    signup_date                     DATE NOT NULL,
    referral_source                 VARCHAR(30) NOT NULL,
    plan_tier                       VARCHAR(30) NOT NULL,
    seats                           INTEGER NOT NULL CHECK (seats > 0),
    is_trial                        BOOLEAN NOT NULL,
    raw_account_churn_flag          BOOLEAN NOT NULL,
    has_churned_subscription_flag   BOOLEAN NOT NULL DEFAULT FALSE,
    has_churn_event_flag            BOOLEAN NOT NULL DEFAULT FALSE,
    dq_churn_indicator_conflict_flag BOOLEAN NOT NULL DEFAULT FALSE,
    _ingested_at                    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.stg_subscriptions (
    subscription_id              VARCHAR(20) PRIMARY KEY,
    account_id                   VARCHAR(20) NOT NULL REFERENCES staging.stg_accounts(account_id),
    start_date                   DATE NOT NULL,
    end_date                     DATE NULL,
    plan_tier                    VARCHAR(30) NOT NULL,
    seats                        INTEGER NOT NULL CHECK (seats > 0),
    mrr_amount_usd               NUMERIC(12, 2) NOT NULL CHECK (mrr_amount_usd >= 0),
    arr_amount_usd               NUMERIC(14, 2) NOT NULL CHECK (arr_amount_usd >= 0),
    unit_price_per_seat_usd      NUMERIC(10, 2) NOT NULL CHECK (unit_price_per_seat_usd >= 0),
    is_trial                     BOOLEAN NOT NULL,
    upgrade_flag                 BOOLEAN NOT NULL,
    downgrade_flag               BOOLEAN NOT NULL,
    churn_flag                   BOOLEAN NOT NULL,
    billing_frequency            VARCHAR(20) NOT NULL,
    auto_renew_flag              BOOLEAN NOT NULL,
    dq_conflicting_movement_flag BOOLEAN NOT NULL,
    dq_pricing_valid_flag        BOOLEAN NOT NULL,
    dq_arr_valid_flag            BOOLEAN NOT NULL,
    _ingested_at                 TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_stg_sub_dates CHECK (end_date IS NULL OR end_date >= start_date)
);

CREATE TABLE IF NOT EXISTS staging.stg_subscription_monthly (
    sub_month_sk                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subscription_id              VARCHAR(20) NOT NULL REFERENCES staging.stg_subscriptions(subscription_id),
    account_id                   VARCHAR(20) NOT NULL REFERENCES staging.stg_accounts(account_id),
    snapshot_month_start         DATE NOT NULL,
    snapshot_month_end           DATE NOT NULL,
    start_date                   DATE NOT NULL,
    end_date                     DATE NULL,
    plan_tier                    VARCHAR(30) NOT NULL,
    billing_frequency            VARCHAR(20) NOT NULL,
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
    CONSTRAINT uq_stg_sub_month UNIQUE (subscription_id, snapshot_month_end)
);

CREATE TABLE IF NOT EXISTS staging.stg_churn_events (
    churn_event_id            VARCHAR(20) PRIMARY KEY,
    account_id                VARCHAR(20) NOT NULL REFERENCES staging.stg_accounts(account_id),
    churn_date                DATE NOT NULL,
    reason_code               VARCHAR(30) NOT NULL,
    refund_amount_usd         NUMERIC(12, 2) NOT NULL CHECK (refund_amount_usd >= 0),
    preceding_upgrade_flag    BOOLEAN NOT NULL,
    preceding_downgrade_flag  BOOLEAN NOT NULL,
    is_reactivation           BOOLEAN NOT NULL,
    feedback_text             TEXT NULL,
    _ingested_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.stg_support_tickets (
    ticket_id                    VARCHAR(20) PRIMARY KEY,
    account_id                   VARCHAR(20) NOT NULL REFERENCES staging.stg_accounts(account_id),
    submitted_at                 DATE NOT NULL,
    closed_at                    TIMESTAMP NOT NULL,
    resolution_time_hours        INTEGER NOT NULL CHECK (resolution_time_hours > 0),
    priority                     VARCHAR(20) NOT NULL,
    first_response_time_minutes  INTEGER NOT NULL CHECK (first_response_time_minutes > 0),
    satisfaction_score           SMALLINT NULL CHECK (satisfaction_score IS NULL OR satisfaction_score BETWEEN 1 AND 5),
    escalation_flag              BOOLEAN NOT NULL,
    _ingested_at                 TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_stg_ticket_dates CHECK (closed_at::DATE >= submitted_at)
);

CREATE TABLE IF NOT EXISTS staging.stg_feature_usage (
    usage_sk                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_usage_id           VARCHAR(20) NOT NULL,
    subscription_id           VARCHAR(20) NOT NULL REFERENCES staging.stg_subscriptions(subscription_id),
    account_id                VARCHAR(20) NOT NULL REFERENCES staging.stg_accounts(account_id),
    usage_date                DATE NOT NULL,
    feature_name              VARCHAR(50) NOT NULL,
    usage_count               INTEGER NOT NULL CHECK (usage_count >= 0),
    usage_duration_secs       INTEGER NOT NULL CHECK (usage_duration_secs >= 0),
    error_count               INTEGER NOT NULL CHECK (error_count >= 0),
    is_beta_feature           BOOLEAN NOT NULL,
    is_within_sub_window      BOOLEAN NOT NULL,
    dq_usage_window_status    VARCHAR(20) NOT NULL,
    dq_duplicate_usage_id_flag BOOLEAN NOT NULL,
    _source_row_num           INTEGER NOT NULL,
    _ingested_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
