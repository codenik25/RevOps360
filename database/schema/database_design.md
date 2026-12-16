# Database Design — RevOps360 PostgreSQL Warehouse

**Document Version:** 1.0 (Day 1 Baseline)  
**Date:** 2026-12-16  
**Target RDBMS:** PostgreSQL 15+  
**Architecture:** Medallion / Three-Schema Analytical Warehouse (`raw`, `staging`, `marts`)

---

## 1. Architecture Overview & Three-Schema Design

RevOps360 separates ingestion, cleansing/conformance, and dimensional analytics across three PostgreSQL schemas:

| Schema | Role | Mutability & Governance | Key Responsibilities |
| :--- | :--- | :--- | :--- |
| **`raw`** | Immutable Landing Zone | Append/Reload from `data/raw/` CSVs; no transformations | Exact mirror of source CSV columns (typed safely or `TEXT` landing) + ingestion metadata (`_ingested_at`, `_source_file`). **No strict PK enforced on `raw.ravenstack_feature_usage`** due to `DQ-001` (`usage_id` collisions). |
| **`staging`** | Cleansing, Deduplication & Conformance | Rebuilt deterministically via SQL/ETL | Type casting, null normalization, surrogate key assignment (`usage_sk`), DQ audit flags (`DQ-001`–`DQ-006`), calendar date-spine expansion of subscriptions, and source-to-target conformance. |
| **`marts`** | Star-Schema Analytics & BI Layer | Dimensional model (`dim_*`, `fact_*`) + governed KPI views | Conformed dimensions and grain-enforced fact tables optimized for Power BI, Python ML/forecasting, and backend API queries. |

---

## 2. Entity Relationship Diagram (`marts` Star Schema)

```mermaid
erDiagram
    dim_date ||--o{ fact_subscription_monthly : "snapshot_month_key"
    dim_customer ||--o{ fact_subscription_monthly : "customer_sk"
    dim_plan ||--o{ fact_subscription_monthly : "plan_sk"
    dim_channel ||--o{ fact_subscription_monthly : "channel_sk"

    dim_date ||--o{ fact_support_ticket : "submitted_date_key"
    dim_customer ||--o{ fact_support_ticket : "customer_sk"

    dim_date ||--o{ fact_churn_event : "churn_date_key"
    dim_customer ||--o{ fact_churn_event : "customer_sk"

    dim_date ||--o{ fact_feature_usage_daily : "usage_date_key"
    dim_customer ||--o{ fact_feature_usage_daily : "customer_sk"
    dim_plan ||--o{ fact_feature_usage_daily : "plan_sk"

    dim_date ||--o{ fact_invoice : "invoice_date_key"
    dim_customer ||--o{ fact_invoice : "customer_sk"
    dim_plan ||--o{ fact_invoice : "plan_sk"

    dim_date ||--o{ fact_campaign_daily : "campaign_date_key"
    dim_channel ||--o{ fact_campaign_daily : "channel_sk"

    dim_date ||--o{ fact_opportunity : "created_date_key"
    dim_customer ||--o{ fact_opportunity : "customer_sk"
    dim_channel ||--o{ fact_opportunity : "channel_sk"
    dim_plan ||--o{ fact_opportunity : "proposed_plan_sk"

    dim_customer {
        int customer_sk PK
        varchar account_id UK
        varchar account_name
        varchar industry
        varchar country
        date signup_date
        int channel_sk FK
        int initial_plan_sk FK
        int account_seats
        boolean initial_is_trial
        boolean raw_account_churn_flag
    }

    dim_plan {
        int plan_sk PK
        varchar plan_tier
        varchar billing_frequency
        numeric unit_price_per_seat_usd
        boolean is_trial_plan
    }

    dim_date {
        int date_key PK
        date full_date UK
        int year_num
        int quarter_num
        int month_num
        varchar month_name
        varchar year_month
        date month_start_date
        date month_end_date
        boolean is_month_end
    }

    dim_channel {
        int channel_sk PK
        varchar channel_code UK
        varchar channel_group
        boolean is_paid_channel
    }

    fact_subscription_monthly {
        bigint sub_month_sk PK
        int snapshot_month_key FK
        varchar subscription_id
        int customer_sk FK
        int plan_sk FK
        int channel_sk FK
        int seats
        numeric mrr_amount_usd
        numeric arr_amount_usd
        boolean is_trial
        boolean is_active_at_month_end
        boolean churned_in_month_flag
        boolean dq_conflicting_movement_flag
    }

    fact_support_ticket {
        bigint ticket_sk PK
        varchar ticket_id UK
        int customer_sk FK
        int submitted_date_key FK
        int closed_date_key FK
        varchar priority
        int resolution_time_hours
        int first_response_time_minutes
        smallint satisfaction_score
        boolean escalation_flag
    }

    fact_churn_event {
        bigint churn_event_sk PK
        varchar churn_event_id UK
        int customer_sk FK
        int churn_date_key FK
        varchar reason_code
        numeric refund_amount_usd
        boolean preceding_upgrade_flag
        boolean preceding_downgrade_flag
        boolean is_reactivation
        text feedback_text
    }

    fact_feature_usage_daily {
        bigint usage_sk PK
        varchar source_usage_id
        varchar subscription_id
        int customer_sk FK
        int plan_sk FK
        int usage_date_key FK
        varchar feature_name
        int usage_count
        int usage_duration_secs
        int error_count
        boolean is_beta_feature
        boolean is_within_sub_window
    }

    fact_invoice {
        bigint invoice_sk PK
        varchar invoice_id UK
        int customer_sk FK
        int plan_sk FK
        int invoice_date_key FK
        numeric invoice_amount_usd
        varchar invoice_status
    }

    fact_campaign_daily {
        bigint campaign_daily_sk PK
        int campaign_date_key FK
        int channel_sk FK
        varchar campaign_id
        numeric spend_usd
        int impressions
        int clicks
        int conversions
    }

    fact_opportunity {
        bigint opportunity_sk PK
        varchar opportunity_id UK
        int customer_sk FK
        int channel_sk FK
        int proposed_plan_sk FK
        int created_date_key FK
        int close_date_key FK
        varchar stage_name
        numeric expected_arr_usd
        boolean is_closed
        boolean is_won
    }
```

---

## 3. Layer 1 (`raw`) & Layer 2 (`staging`) Source Mapping

### 3.1 `raw` Schema Tables (Direct CSV Mirrors)

| Raw Table | Source CSV | Rows | Natural Key Status | Notes |
| :--- | :--- | ---: | :--- | :--- |
| `raw.ravenstack_accounts` | `ravenstack_accounts.csv` | 500 | `account_id` unique | 10 source columns + `_ingested_at` |
| `raw.ravenstack_subscriptions` | `ravenstack_subscriptions.csv` | 5,000 | `subscription_id` unique | 14 source columns + `_ingested_at` |
| `raw.ravenstack_churn_events` | `ravenstack_churn_events.csv` | 600 | `churn_event_id` unique | 9 source columns + `_ingested_at` |
| `raw.ravenstack_support_tickets` | `ravenstack_support_tickets.csv` | 2,000 | `ticket_id` unique | 9 source columns + `_ingested_at` |
| `raw.ravenstack_feature_usage` | `ravenstack_feature_usage.csv` | 25,000 | **No PK in `raw`** (`DQ-001`) | 21 duplicate `usage_id`s; loaded without PK |
| `raw.pending_invoices` | *Pending (`SRC-006`)* | 0 | `TBD` | Placeholder until billing CSV acquired |
| `raw.pending_marketing_campaigns` | *Pending (`SRC-008`)* | 0 | `TBD` | Placeholder until campaign CSV acquired |
| `raw.pending_sales_opportunities` | *Pending (`SRC-009`)* | 0 | `TBD` | Placeholder until CRM CSV acquired |

### 3.2 `staging` Transformations & Data Quality Rules

| Staging Model | Source(s) | Key Transformations & DQ Remediations |
| :--- | :--- | :--- |
| `staging.stg_accounts` | `raw.ravenstack_accounts` | Trim strings; cast `signup_date::DATE`, `seats::INT`, booleans; normalize `referral_source` lowercase; preserve `churn_flag` as `raw_account_churn_flag` (`DQ-003`). |
| `staging.stg_subscriptions` | `raw.ravenstack_subscriptions` | Cast dates/numerics (`mrr_amount::NUMERIC(12,2)`); validate `arr_amount = mrr_amount * 12`; add `dq_conflicting_movement_flag = (upgrade_flag AND downgrade_flag)` (`DQ-004`); derive `unit_price_per_seat = CASE WHEN is_trial THEN 0 ELSE mrr_amount / NULLIF(seats,0) END`. |
| `staging.stg_subscription_monthly` | `staging.stg_subscriptions` + calendar spine | Expand each subscription across `month_end_date` from `date_trunc('month', start_date)` to `COALESCE(date_trunc('month', end_date), '2024-12-01')` to enable opening-base MRR/logo churn (`KPI-001`–`KPI-010`). |
| `staging.stg_churn_events` | `raw.ravenstack_churn_events` | Cast `churn_date::DATE`, `refund_amount_usd::NUMERIC(12,2)`; retain `NULL` in `feedback_text` (`DQ-006`). |
| `staging.stg_support_tickets` | `raw.ravenstack_support_tickets` | Cast `submitted_at::DATE`, `closed_at::TIMESTAMP`, integers; keep `satisfaction_score` as nullable `SMALLINT` (`DQ-005` — do not impute 0). |
| `staging.stg_feature_usage` | `raw.ravenstack_feature_usage` | Assign deterministic surrogate `usage_sk` via `ROW_NUMBER()` (`DQ-001`); keep `usage_id` as `source_usage_id`; join `stg_subscriptions` to set `is_within_sub_window` boolean (`DQ-002`). |

---

## 4. Layer 3 (`marts`) Detailed Table Specifications

### 4.1 Dimension Tables

#### `marts.dim_customer`
- **Table Purpose:** Conformed customer/account master dimension storing firmographics, signup metadata, and original acquisition channel.
- **Grain:** One row per unique account (`account_id`).

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `customer_sk` | `INTEGER GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key | Warehouse surrogate primary key |
| `account_id` | `VARCHAR(20)` | `UNIQUE` | `NOT NULL` | `accounts.account_id` | Source business identifier (`A-xxxxxx`) |
| `account_name` | `VARCHAR(100)` | — | `NOT NULL` | `accounts.account_name` | Customer company display name |
| `industry` | `VARCHAR(50)` | — | `NOT NULL` | `accounts.industry` | Industry vertical (`DevTools`, `FinTech`, etc.) |
| `country` | `VARCHAR(10)` | — | `NOT NULL` | `accounts.country` | ISO-style country code (`US`, `UK`, `IN`, etc.) |
| `signup_date` | `DATE` | — | `NOT NULL` | `accounts.signup_date` | Original account registration date |
| `signup_month_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TO_CHAR(DATE_TRUNC('month', signup_date), 'YYYYMMDD')::INT` | Cohort month key for retention cohorts |
| `channel_sk` | `INTEGER` | **FK -> `dim_channel.channel_sk`** | `NOT NULL` | Lookup via `accounts.referral_source` | Acquisition channel surrogate key |
| `initial_plan_sk` | `INTEGER` | **FK -> `dim_plan.plan_sk`** | `NULL` | Lookup via `accounts.plan_tier` + `accounts.is_trial` (`billing_frequency='unknown'`) | Initial account-level plan snapshot |
| `account_seats` | `INTEGER` | — | `NOT NULL` | `accounts.seats` | Initial seat count recorded on account profile |
| `initial_is_trial` | `BOOLEAN` | — | `NOT NULL` | `accounts.is_trial` | Account-level trial indicator at signup |
| `raw_account_churn_flag` | `BOOLEAN` | — | `NOT NULL` | `accounts.churn_flag` | Raw account churn flag (preserved for DQ audit; see `DQ-003`) |

---

#### `marts.dim_plan`
- **Table Purpose:** Conformed subscription plan catalog separating plan tier, billing cadence, and trial status.
- **Grain:** One row per distinct `(plan_tier, billing_frequency, is_trial_plan)` combination. *(Note: Dedicated `SRC-010` catalog is pending; derived cleanly from `SRC-002` observed values.)*

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `plan_sk` | `INTEGER GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key | Warehouse surrogate primary key |
| `plan_tier` | `VARCHAR(30)` | — | `NOT NULL` | `subscriptions.plan_tier` | Tier name (`Basic`, `Pro`, `Enterprise`) |
| `billing_frequency` | `VARCHAR(20)` | — | `NOT NULL` | `subscriptions.billing_frequency` | Billing cadence (`monthly`, `annual`, `unknown` for account-only lookup) |
| `is_trial_plan` | `BOOLEAN` | — | `NOT NULL` | `subscriptions.is_trial` | Whether the plan configuration is a zero-MRR trial |
| `unit_price_per_seat_usd` | `NUMERIC(10,2)` | — | `NOT NULL` | Derived from `SRC-002`: `0` (trial), `19` (Basic), `49` (Pro), `199` (Enterprise) | Monthly recurring list price per seat in USD |
| `tier_rank` | `SMALLINT` | — | `NOT NULL` | `1` (Basic), `2` (Pro), `3` (Enterprise) | Ordinal rank for upgrade/downgrade comparisons |

*(Unique constraint on `(plan_tier, billing_frequency, is_trial_plan)`)*

---

#### `marts.dim_date`
- **Table Purpose:** Conformed calendar dimension covering `2023-01-01` through `2026-12-31` (including forecast horizon).
- **Grain:** One row per calendar day.

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `date_key` | `INTEGER` | **PK** | `NOT NULL` | Generated (`YYYYMMDD`, e.g., `20241231`) | Integer smart date key |
| `full_date` | `DATE` | `UNIQUE` | `NOT NULL` | Generated calendar series | Actual SQL `DATE` |
| `year_num` | `SMALLINT` | — | `NOT NULL` | `EXTRACT(YEAR FROM full_date)` | Calendar year (e.g., `2024`) |
| `quarter_num` | `SMALLINT` | — | `NOT NULL` | `EXTRACT(QUARTER FROM full_date)` | Calendar quarter (`1`–`4`) |
| `year_quarter` | `VARCHAR(7)` | — | `NOT NULL` | `YYYY-Q#` | Year-quarter label (e.g., `2024-Q4`) |
| `month_num` | `SMALLINT` | — | `NOT NULL` | `EXTRACT(MONTH FROM full_date)` | Month number (`1`–`12`) |
| `month_name` | `VARCHAR(15)` | — | `NOT NULL` | `TO_CHAR(full_date, 'Month')` | Full month name |
| `year_month` | `VARCHAR(7)` | — | `NOT NULL` | `TO_CHAR(full_date, 'YYYY-MM')` | Year-month string (`2024-12`) |
| `month_start_date` | `DATE` | — | `NOT NULL` | `DATE_TRUNC('month', full_date)::DATE` | First calendar day of the month |
| `month_end_date` | `DATE` | — | `NOT NULL` | `(DATE_TRUNC('month', full_date) + INTERVAL '1 month - 1 day')::DATE` | Last calendar day of the month |
| `is_month_end` | `BOOLEAN` | — | `NOT NULL` | `full_date = month_end_date` | Indicator for monthly snapshot joins |

---

#### `marts.dim_channel`
- **Table Purpose:** Acquisition and marketing channel dimension conformed across customer signups (`accounts.referral_source`) and future marketing/sales feeds.
- **Grain:** One row per channel code.

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `channel_sk` | `INTEGER GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key | Warehouse surrogate primary key |
| `channel_code` | `VARCHAR(30)` | `UNIQUE` | `NOT NULL` | `accounts.referral_source` (`organic`, `ads`, `event`, `partner`, `other`) | Canonical lowercase channel identifier |
| `channel_group` | `VARCHAR(30)` | — | `NOT NULL` | Mapped (`Inbound`, `Paid Media`, `Field/Events`, `Partnerships`, `Other`) | Executive channel grouping |
| `is_paid_channel` | `BOOLEAN` | — | `NOT NULL` | `TRUE` for `ads`, `event`; `FALSE` for `organic`; `TBD` for `partner`/`other` | Indicates direct acquisition spend channel |

---

### 4.2 Fact Tables

#### `marts.fact_subscription_monthly`
- **Table Purpose:** Core monthly SaaS recurring revenue and retention snapshot supporting MRR, ARR, NRR, GRR, ARPC, Expansion MRR, and Churn analytics.
- **Data Grain:** One row per `(subscription_id, snapshot_month_key)` for every month a subscription is active or churns. *(Derived in `staging` from `SRC-002` date-spine expansion.)*

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `sub_month_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key | Fact surrogate key |
| `snapshot_month_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `month_end_date` key (`YYYYMMDD`) | Month-end snapshot date key |
| `subscription_id` | `VARCHAR(20)` | — | `NOT NULL` | `subscriptions.subscription_id` | Source subscription identifier (`S-xxxxxx`) |
| `customer_sk` | `INTEGER` | **FK -> `dim_customer.customer_sk`** | `NOT NULL` | Lookup via `subscriptions.account_id` | Customer dimension key |
| `plan_sk` | `INTEGER` | **FK -> `dim_plan.plan_sk`** | `NOT NULL` | Lookup via `(plan_tier, billing_frequency, is_trial)` | Subscription plan dimension key |
| `channel_sk` | `INTEGER` | **FK -> `dim_channel.channel_sk`** | `NOT NULL` | Inherited from `dim_customer.channel_sk` | Customer acquisition channel key |
| `start_date` | `DATE` | — | `NOT NULL` | `subscriptions.start_date` | Subscription start date |
| `end_date` | `DATE` | — | `NULL` | `subscriptions.end_date` | Subscription cancellation/end date (`NULL` if active) |
| `seats` | `INTEGER` | — | `NOT NULL` | `subscriptions.seats` | Contracted seats on subscription |
| `mrr_amount_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | `subscriptions.mrr_amount` (set to `0` if churned prior to month-end; opening MRR retained in `opening_mrr_usd`) | Ending active MRR at month-end |
| `opening_mrr_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | Lag of prior month `mrr_amount_usd` per `subscription_id` | Prior month-end MRR for waterfall & NRR/GRR |
| `arr_amount_usd` | `NUMERIC(14,2)` | — | `NOT NULL` | `mrr_amount_usd * 12` | Annualized recurring revenue at month-end |
| `is_trial` | `BOOLEAN` | — | `NOT NULL` | `subscriptions.is_trial` | Trial subscription flag |
| `auto_renew_flag` | `BOOLEAN` | — | `NOT NULL` | `subscriptions.auto_renew_flag` | Auto-renewal enabled flag |
| `is_active_at_month_end` | `BOOLEAN` | — | `NOT NULL` | `end_date IS NULL OR end_date > month_end_date` | True if active after month-end cutoff |
| `churned_in_month_flag` | `BOOLEAN` | — | `NOT NULL` | `subscriptions.churn_flag AND DATE_TRUNC('month', end_date) = month_start_date` | True in the exact month the subscription ended |
| `dq_conflicting_movement_flag` | `BOOLEAN` | — | `NOT NULL` | `upgrade_flag AND downgrade_flag` (`DQ-004`) | Flags 23 raw rows with conflicting movement booleans |

*(Unique constraint on `(subscription_id, snapshot_month_key)`)*

---

#### `marts.fact_support_ticket`
- **Table Purpose:** Operational support workload, SLA responsiveness, escalation, and CSAT tracking linked to customers and dates.
- **Data Grain:** One row per support ticket (`ticket_id`). Mapped from `SRC-004` (`ravenstack_support_tickets.csv`).

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ticket_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key | Fact surrogate key |
| `ticket_id` | `VARCHAR(20)` | `UNIQUE` | `NOT NULL` | `support_tickets.ticket_id` | Source ticket identifier (`T-xxxxxx`) |
| `customer_sk` | `INTEGER` | **FK -> `dim_customer.customer_sk`** | `NOT NULL` | Lookup via `support_tickets.account_id` | Customer dimension key |
| `submitted_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TO_CHAR(submitted_at, 'YYYYMMDD')::INT` | Ticket submission date key |
| `closed_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TO_CHAR(closed_at::DATE, 'YYYYMMDD')::INT` | Ticket closure date key |
| `submitted_at` | `DATE` | — | `NOT NULL` | `support_tickets.submitted_at` | Ticket submission date |
| `closed_at` | `TIMESTAMP` | — | `NOT NULL` | `support_tickets.closed_at` | Ticket closure timestamp |
| `priority` | `VARCHAR(20)` | — | `NOT NULL` | `support_tickets.priority` | Priority tier (`urgent`, `high`, `medium`, `low`) |
| `resolution_time_hours` | `INTEGER` | — | `NOT NULL` | `support_tickets.resolution_time_hours` | Time to resolve in hours (1–72) |
| `first_response_time_minutes` | `INTEGER` | — | `NOT NULL` | `support_tickets.first_response_time_minutes` | First agent response time in minutes (1–180) |
| `satisfaction_score` | `SMALLINT` | — | `NULL` | `support_tickets.satisfaction_score` (`DQ-005`: 41.25% null; observed range 3–5) | Customer satisfaction rating (unimputed) |
| `escalation_flag` | `BOOLEAN` | — | `NOT NULL` | `support_tickets.escalation_flag` | True if ticket was escalated |

---

#### `marts.fact_churn_event` *(Supplementary Available Fact from `SRC-003`)*
- **Table Purpose:** Captures explicit customer cancellation events, structured churn reason codes, refunds, and reactivation indicators.
- **Data Grain:** One row per churn event (`churn_event_id`). Mapped from `SRC-003` (`ravenstack_churn_events.csv`).

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `churn_event_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key | Fact surrogate key |
| `churn_event_id` | `VARCHAR(20)` | `UNIQUE` | `NOT NULL` | `churn_events.churn_event_id` | Source event identifier (`C-xxxxxx`) |
| `customer_sk` | `INTEGER` | **FK -> `dim_customer.customer_sk`** | `NOT NULL` | Lookup via `churn_events.account_id` | Customer dimension key |
| `churn_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TO_CHAR(churn_date, 'YYYYMMDD')::INT` | Churn event date key |
| `reason_code` | `VARCHAR(30)` | — | `NOT NULL` | `churn_events.reason_code` | Reason (`features`, `support`, `budget`, `unknown`, `competitor`, `pricing`) |
| `refund_amount_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | `churn_events.refund_amount_usd` | Refund issued in USD |
| `preceding_upgrade_flag` | `BOOLEAN` | — | `NOT NULL` | `churn_events.preceding_upgrade_flag` | Upgrade preceded the churn event |
| `preceding_downgrade_flag` | `BOOLEAN` | — | `NOT NULL` | `churn_events.preceding_downgrade_flag` | Downgrade preceded the churn event |
| `is_reactivation` | `BOOLEAN` | — | `NOT NULL` | `churn_events.is_reactivation` | Indicates post-churn reactivation context |
| `feedback_text` | `TEXT` | — | `NULL` | `churn_events.feedback_text` (`DQ-006`: 24.7% null) | Qualitative exit feedback |

---

#### `marts.fact_feature_usage_daily` *(Supplementary Available Fact from `SRC-005`)*
- **Table Purpose:** Tracks product feature adoption, engagement duration, and application errors for behavioral churn modeling.
- **Data Grain:** One row per raw telemetry event (post-surrogate-key assignment due to `DQ-001` collisions on `usage_id` and composite key). Mapped from `SRC-005`.

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping & Transformation | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `usage_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated surrogate key (`DQ-001` remediation) | Unique warehouse surrogate key |
| `source_usage_id` | `VARCHAR(20)` | — | `NOT NULL` | `feature_usage.usage_id` (non-unique in raw) | Original source identifier |
| `subscription_id` | `VARCHAR(20)` | — | `NOT NULL` | `feature_usage.subscription_id` | Associated subscription ID |
| `customer_sk` | `INTEGER` | **FK -> `dim_customer.customer_sk`** | `NOT NULL` | Resolved via `subscriptions.account_id` | Customer dimension key |
| `plan_sk` | `INTEGER` | **FK -> `dim_plan.plan_sk`** | `NOT NULL` | Resolved via `subscriptions` | Plan dimension key |
| `usage_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TO_CHAR(usage_date, 'YYYYMMDD')::INT` | Usage event date key |
| `feature_name` | `VARCHAR(50)` | — | `NOT NULL` | `feature_usage.feature_name` | Product feature (`feature_1`–`feature_40`) |
| `usage_count` | `INTEGER` | — | `NOT NULL` | `feature_usage.usage_count` | Number of feature invocations |
| `usage_duration_secs` | `INTEGER` | — | `NOT NULL` | `feature_usage.usage_duration_secs` | Session/feature duration in seconds |
| `error_count` | `INTEGER` | — | `NOT NULL` | `feature_usage.error_count` | Errors encountered during usage |
| `is_beta_feature` | `BOOLEAN` | — | `NOT NULL` | `feature_usage.is_beta_feature` | True if beta feature |
| `is_within_sub_window` | `BOOLEAN` | — | `NOT NULL` | `usage_date BETWEEN sub.start_date AND COALESCE(sub.end_date, '2024-12-31')` (`DQ-002`) | Audit flag distinguishing in-window vs. out-of-window synthetic rows |

---

#### `marts.fact_invoice` *(Pending Source `SRC-006` — Schema Reserved)*
- **Table Purpose:** Tracks cash billing invoices, payment status, taxes, and discounts, strictly separated from MRR/ARR.
- **Data Grain:** One row per invoice line or invoice (`invoice_id`). **All source mappings are `TBD` pending `SRC-006`.**

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `invoice_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated | Warehouse surrogate key |
| `invoice_id` | `VARCHAR(30)` | `UNIQUE` | `NOT NULL` | `TBD` (`SRC-006`) | Billing system invoice ID |
| `customer_sk` | `INTEGER` | **FK -> `dim_customer.customer_sk`** | `NOT NULL` | `TBD` (`SRC-006.account_id`) | Customer key |
| `plan_sk` | `INTEGER` | **FK -> `dim_plan.plan_sk`** | `NULL` | `TBD` (`SRC-006`) | Plan key if tied to subscription |
| `invoice_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TBD` (`SRC-006.invoice_date`) | Invoice issue date key |
| `due_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NULL` | `TBD` (`SRC-006.due_date`) | Payment due date key |
| `subscription_id` | `VARCHAR(20)` | — | `NULL` | `TBD` (`SRC-006.subscription_id`) | Related subscription ID |
| `invoice_amount_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | `TBD` (`SRC-006`) | Gross billed amount in USD |
| `tax_amount_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | `TBD` (`SRC-006`) | Tax amount in USD |
| `discount_amount_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | `TBD` (`SRC-006`) | Applied discount in USD |
| `invoice_status` | `VARCHAR(20)` | — | `NOT NULL` | `TBD` (`SRC-006`) | Status (`paid`, `open`, `void`, `refunded`) |

---

#### `marts.fact_campaign_daily` *(Pending Source `SRC-008` — Schema Reserved)*
- **Table Purpose:** Daily marketing campaign performance and spend ledger for CAC and Campaign ROI analysis.
- **Data Grain:** One row per `(campaign_id, campaign_date_key, channel_sk)`. **All source mappings are `TBD` pending `SRC-008`.**

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `campaign_daily_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated | Warehouse surrogate key |
| `campaign_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TBD` (`SRC-008.date`) | Campaign activity date key |
| `channel_sk` | `INTEGER` | **FK -> `dim_channel.channel_sk`** | `NOT NULL` | `TBD` (`SRC-008.channel`) | Marketing channel key |
| `campaign_id` | `VARCHAR(40)` | — | `NOT NULL` | `TBD` (`SRC-008.campaign_id`) | Marketing campaign identifier |
| `campaign_name` | `VARCHAR(150)` | — | `NOT NULL` | `TBD` (`SRC-008.campaign_name`) | Campaign display name |
| `spend_usd` | `NUMERIC(12,2)` | — | `NOT NULL` | `TBD` (`SRC-008.spend`) | Daily media/campaign spend in USD |
| `impressions` | `INTEGER` | — | `NOT NULL` | `TBD` (`SRC-008.impressions`) | Ad impressions served |
| `clicks` | `INTEGER` | — | `NOT NULL` | `TBD` (`SRC-008.clicks`) | Ad clicks recorded |
| `leads_generated` | `INTEGER` | — | `NOT NULL` | `TBD` (`SRC-008.leads`) | Qualified leads attributed |

---

#### `marts.fact_opportunity` *(Pending Source `SRC-009` — Schema Reserved)*
- **Table Purpose:** CRM sales pipeline opportunities supporting Win Rate, Sales Conversion Rate, Stage Drop-Off, and Average Sales Cycle.
- **Data Grain:** One row per sales opportunity (`opportunity_id`). **All source mappings are `TBD` pending `SRC-009`.**

| Column Name | Data Type | PK / FK | Nullable | Source Field Mapping | Business Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `opportunity_sk` | `BIGINT GENERATED ALWAYS AS IDENTITY` | **PK** | `NOT NULL` | Generated | Warehouse surrogate key |
| `opportunity_id` | `VARCHAR(30)` | `UNIQUE` | `NOT NULL` | `TBD` (`SRC-009.opportunity_id`) | CRM opportunity identifier |
| `customer_sk` | `INTEGER` | **FK -> `dim_customer.customer_sk`** | `NULL` | `TBD` (`SRC-009.account_id`; nullable for lost prospects) | Linked customer key if converted/known |
| `channel_sk` | `INTEGER` | **FK -> `dim_channel.channel_sk`** | `NOT NULL` | `TBD` (`SRC-009.lead_source`) | Sourced marketing/sales channel |
| `proposed_plan_sk` | `INTEGER` | **FK -> `dim_plan.plan_sk`** | `NULL` | `TBD` (`SRC-009.plan_tier`) | Target subscription plan |
| `created_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NOT NULL` | `TBD` (`SRC-009.created_date`) | Opportunity creation date key |
| `close_date_key` | `INTEGER` | **FK -> `dim_date.date_key`** | `NULL` | `TBD` (`SRC-009.close_date`) | Actual/expected close date key |
| `stage_name` | `VARCHAR(40)` | — | `NOT NULL` | `TBD` (`SRC-009.stage_name`) | Current/final CRM pipeline stage |
| `expected_arr_usd` | `NUMERIC(14,2)` | — | `NOT NULL` | `TBD` (`SRC-009.amount_arr`) | Pipeline ARR value |
| `is_closed` | `BOOLEAN` | — | `NOT NULL` | `TBD` (`SRC-009.is_closed`) | True if deal is closed (won or lost) |
| `is_won` | `BOOLEAN` | — | `NOT NULL` | `TBD` (`SRC-009.is_won`) | True if deal closed won |
| `sales_cycle_days` | `INTEGER` | — | `NULL` | `TBD` (`close_date - created_date`) | Elapsed days from creation to close |

---

## 5. Recommended Indexes

To satisfy `< 2s` analytical query SLAs (`NFR-003`):
- **Primary & Unique Indexes:** Automatic B-Tree indexes on all `_sk` PKs and business keys (`account_id`, `ticket_id`, `churn_event_id`, `(subscription_id, snapshot_month_key)`).
- **Fact Foreign-Key & Filter Indexes:**
  - `idx_fsm_month_cust` on `marts.fact_subscription_monthly (snapshot_month_key, customer_sk)` — speeds up account-month MRR aggregation, NRR/GRR, and logo churn.
  - `idx_fsm_plan_active` on `marts.fact_subscription_monthly (plan_sk, is_active_at_month_end)` — accelerates plan revenue breakdowns.
  - `idx_fst_cust_date` on `marts.fact_support_ticket (customer_sk, submitted_date_key)` — accelerates ticket-to-churn joins and SLA trends.
  - `idx_fce_cust_date` on `marts.fact_churn_event (customer_sk, churn_date_key)`.
  - `idx_ffu_cust_date` on `marts.fact_feature_usage_daily (customer_sk, usage_date_key)` and `idx_ffu_sub` on `(subscription_id)`.
  - `idx_dim_date_ym` on `marts.dim_date (year_month, is_month_end)`.

---

## 6. Normalization & Modeling Decisions

1. **`raw` vs. `marts` Normalization Strategy:**
   - `raw` mirrors source files in 1NF without artificial splitting to guarantee lossless ingestion.
   - `marts` adopts a **Kimball Dimensional Star Schema** (denormalized dimensions, 3NF-normalized lookup keys via surrogate `_sk` foreign keys) rather than pure 3NF for facts, minimizing join depth for Power BI DirectQuery/Import and SQL KPI views.
2. **Account-Level vs. Subscription-Level Granularity (`DQ-003`):**
   - `fact_subscription_monthly` stays at **`subscription_id × month`** grain so plan-tier, billing-frequency, and subscription-churn analyses remain exact, while reporting views roll up to **`customer_sk × month`** for Logo Churn, ARPC, NRR, and GRR.
3. **Outrigger / Degenerate Dimensions:**
   - `subscription_id` and `feature_name` are stored as degenerate attributes in `fact_subscription_monthly` and `fact_feature_usage_daily` rather than creating sparse 5,000-row subscription dimensions.
4. **Trial & Zero-MRR Isolation:**
   - `is_trial` is retained on both `dim_plan` and `fact_subscription_monthly` so SQL views cleanly filter `is_trial = FALSE` for financial MRR/ARR while preserving `is_trial = TRUE` for trial conversion analysis.

---

## 7. Reporting-Layer Design (`marts` Views)

To enforce `BR-001` (single governed KPI logic across Power BI, Python, and Web UI), the following SQL reporting views will be implemented in `database/views/` on Day 2+:
1. `marts.vw_account_monthly_mrr`: Rolls up `fact_subscription_monthly` to `customer_sk × snapshot_month_key` and classifies each account-month into **New**, **Expansion**, **Contraction**, **Churned**, **Retained**, or **Reactivated** MRR.
2. `marts.vw_executive_kpi_monthly`: Computes monthly **MRR, ARR, MoM Growth %, Active Paying Accounts, Logo Churn %, Retention %, ARPC, NRR %, GRR %, and Expansion MRR**.
3. `marts.vw_cohort_retention_matrix`: Joins `vw_account_monthly_mrr` with `dim_customer.signup_month_key` to produce $M+0, M+1, \dots, M+23$ logo and net dollar retention curves.
4. `marts.vw_customer_health_360`: Account-level 360 summary combining active MRR, subscription count, churn events, refund total, support ticket burden, escalation count, CSAT average, and feature usage telemetry.
5. `marts.vw_plan_revenue_performance`: Plan tier and billing frequency breakdown of active subscriptions, seats, MRR, ARR, and subscription churn rates.
