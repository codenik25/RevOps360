# Governed Analytical SQL Queries — RevOps360 (`Q01`–`Q22`)

All 22 executable SQL queries live in [analytical_queries.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/analytical_queries.sql) and query **only** governed `marts.*` tables and views.

> **Scope Boundary:** Sales pipeline (`KPI-012`, `KPI-013`, `KPI-014`), marketing spend (`KPI-006`, `KPI-011`), and invoiced revenue (`KPI-016`) queries are intentionally omitted because `SRC-006`, `SRC-008`, and `SRC-009` remain **Pending**.

---

## 1. Revenue Queries (`Q01`–`Q06`)

### `Q01` — Monthly Recurring Revenue (MRR), ARR & ARPC Trend
- **Business Question:** How have MRR, ARR, active paying customers, and ARPC evolved monthly from `2023-01` to `2024-12`?
- **SQL Query:** See `[Q01]` in [analytical_queries.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/analytical_queries.sql) (`marts.vw_mrr_monthly`).
- **KPI Definition:** `KPI-001` (sum of active non-trial `mrr_amount_usd`), `KPI-002` (`MRR * 12`), `KPI-008` (`MRR / active_paying_accounts`).
- **Expected Output Columns:** `year_month`, `active_paying_accounts`, `active_paid_subscriptions`, `active_trial_subscriptions`, `mrr_usd`, `arr_usd`, `arpc_usd`.
- **Business Interpretation:** Tracks compounding recurring scale (`$4,684` MRR in `2023-01` scaling to `$10,159,608` MRR / `$121,915,296` ARR in `2024-12`) alongside ARPC expansion.
- **Relevant Limitations:** Trial subscriptions (`is_trial = TRUE`) are excluded from MRR/ARR; synthetic subscriptions accumulate rapidly with low termination rates (`4,514 / 5,000` remain open).

### `Q02` — Month-over-Month & 3-Month Rolling MRR Growth Rate
- **Business Question:** What is the monthly recurring revenue growth velocity and 3-month smoothed trend?
- **SQL Query:** See `[Q02]` (`marts.vw_revenue_growth_monthly`).
- **KPI Definition:** `KPI-003` ($\frac{\text{MRR}_t - \text{MRR}_{t-1}}{\text{MRR}_{t-1}} \times 100$).
- **Expected Output Columns:** `year_month`, `opening_mrr_usd`, `ending_mrr_usd`, `net_new_mrr_usd`, `mom_mrr_growth_pct`, `rolling_3m_avg_growth_pct`.
- **Business Interpretation:** Distinguishes percentage deceleration (naturally expected as the base grows) from absolute net new MRR acceleration (`+$1.70M` net new MRR in `2024-12`).
- **Relevant Limitations:** `2023-01` has `NULL` growth rate because `opening_mrr_usd = 0`.

### `Q03` — Monthly MRR Waterfall Decomposition
- **Business Question:** How much monthly MRR movement comes from new logos, account expansion, reactivations, contraction, and churn?
- **SQL Query:** See `[Q03]` (`marts.vw_expansion_contraction_monthly`).
- **KPI Definition:** `KPI-015` (Expansion MRR) and account-month MRR waterfall identity: `opening + new + reactivated + expansion - contraction - account_churned = ending`.
- **Expected Output Columns:** `year_month`, `opening_mrr_usd`, `new_mrr_usd`, `expansion_mrr_usd`, `reactivated_mrr_usd`, `contraction_mrr_usd`, `account_churned_mrr_usd`, `cancelled_sub_mrr_usd`, `ending_mrr_usd`, `net_new_mrr_usd`.
- **Business Interpretation:** Shows whether growth is new-logo-led or expansion-led and highlights `cancelled_sub_mrr_usd` from partial subscription cancellations inside active multi-subscription accounts.
- **Relevant Limitations:** Because accounts hold 2–19 subscriptions (`DQ-003`), cancelling one subscription while keeping others active appears as account `contraction_mrr_usd` rather than `account_churned_mrr_usd`.

### `Q04` — Latest Month Revenue & Subscription Mix by Plan Tier and Billing Frequency
- **Business Question:** Which subscription plans and billing cadences generate the most recurring revenue?
- **SQL Query:** See `[Q04]` (`marts.vw_revenue_by_plan`).
- **KPI Definition:** `KPI-001` & `KPI-002` partitioned by `plan_tier` and `billing_frequency`.
- **Expected Output Columns:** `year_month`, `plan_tier`, `billing_frequency`, `active_paying_accounts`, `active_paid_subscriptions`, `active_trial_subscriptions`, `active_paid_seats`, `mrr_usd`, `arr_usd`, `mrr_share_pct`.
- **Business Interpretation:** Quantifies Enterprise dominance (`$199/seat`) vs. Pro (`$49/seat`) and Basic (`$19/seat`) and annual vs. monthly contract mix.
- **Relevant Limitations:** An account holding multiple tiers is counted in `active_paying_accounts` for each tier it holds; do not sum `active_paying_accounts` across rows.

### `Q05` — Latest Month Revenue, ARPC & Market Share by Country
- **Business Question:** Which geographic markets contribute the largest share of ARR and highest ARPC?
- **SQL Query:** See `[Q05]` (`marts.vw_revenue_by_region`).
- **KPI Definition:** `KPI-001`, `KPI-002`, `KPI-008` grouped by `country`.
- **Expected Output Columns:** `year_month`, `country`, `active_paying_accounts`, `active_paid_subscriptions`, `mrr_usd`, `arr_usd`, `arpc_usd`, `mrr_share_pct`.
- **Business Interpretation:** Guides regional GTM investment and localized customer success staffing.
- **Relevant Limitations:** Small sample sizes in minor countries can create volatile regional ARPC.

### `Q06` — Quarterly ARR Run-Rate & QoQ ARR Expansion
- **Business Question:** What is the ending ARR run-rate and net new ARR added each quarter?
- **SQL Query:** See `[Q06]` (`marts.vw_arr_trends`).
- **KPI Definition:** `KPI-002` (quarter-end snapshot ARR; never summed across months).
- **Expected Output Columns:** `year_quarter`, `quarter_end_arr_usd`, `quarterly_net_new_arr_usd`, `qoq_arr_growth_pct`.
- **Business Interpretation:** Executive board-level quarterly ARR pacing without double-counting recurring revenue across months.
- **Relevant Limitations:** `2023-Q1` lacks `qoq_arr_growth_pct` (no prior quarter).

---

## 2. Customer Queries (`Q07`–`Q10`)

### `Q07` — Customer Acquisition & Trial-to-Paid Proxy by Channel
- **Business Question:** Which acquisition channels deliver the most signups, trial conversions, and new paid MRR?
- **SQL Query:** See `[Q07]` (`marts.vw_customer_acquisition_monthly`).
- **KPI Definition:** Channel signup volume and trial-to-paid proxy (`KPI-012` proxy using `initial_is_trial`).
- **Expected Output Columns:** `channel_code`, `channel_group`, `total_signups`, `trial_signups`, `trial_signups_converted_to_paid`, `trial_to_paid_proxy_pct`, `new_paying_accounts`, `total_new_paid_mrr_usd`.
- **Business Interpretation:** Compares channel yield (`organic`, `ads`, `event`, `partner`, `other`) before paid spend data arrives.
- **Relevant Limitations:** Cannot compute CAC (`KPI-006`) or Campaign ROI (`KPI-011`) until `SRC-008` is ingested.

### `Q08` — Gross Revenue CLV & Empirical Cumulative MRR by Segment
- **Business Question:** Which industries, countries, channels, and plan tiers exhibit the highest lifetime value?
- **SQL Query:** See `[Q08]` (`marts.vw_customer_lifetime_value`).
- **KPI Definition:** `KPI-007` ($\text{ARPC} / \text{Monthly Churn Rate}$ with Gross Margin = `100%` `TBD`), plus subscription-churn implied CLV and empirical cumulative MRR.
- **Expected Output Columns:** `segment_type`, `segment_value`, `latest_paying_accounts`, `latest_mrr_usd`, `latest_arpc_usd`, `avg_monthly_logo_churn_pct`, `gross_revenue_clv_logo_usd`, `avg_monthly_sub_churn_pct`, `sub_churn_implied_clv_usd`, `avg_realized_cumulative_mrr_usd`.
- **Business Interpretation:** Provides transparent unit-economics comparisons across segments.
- **Relevant Limitations:** Strict logo churn is `0%` in Pro/Basic and most segments (making logo-based CLV `NULL`); Gross Margin % is `TBD`; `Primary Plan Tier` reflects each account's highest-MRR active tier (`Enterprise` for 427/500 accounts).

### `Q09` — Industry & Channel Customer Segmentation Rollup
- **Business Question:** How are active paying accounts, seats, MRR, and ARPC distributed across Industry × Channel?
- **SQL Query:** See `[Q09]` (`vw_customer_segmentation`).
- **KPI Definition:** `KPI-001`, `KPI-008` at segment grain.
- **Expected Output Columns:** `industry`, `channel_code`, `total_accounts`, `active_paying_accounts`, `total_active_paid_seats`, `total_current_mrr_usd`, `arpc_usd`.
- **Business Interpretation:** Identifies highest-value ICP intersections (`DevTools`, `FinTech`, `Cybersecurity`, etc.).
- **Relevant Limitations:** Snapshot reflects `2024-12` active paying state.

### `Q10` — Top 15 Revenue Accounts & Multi-Subscription Concentration
- **Business Question:** Which accounts represent the highest MRR concentration and concurrent subscription footprint?
- **SQL Query:** See `[Q10]` (`marts.vw_customer_health_360`).
- **KPI Definition:** Account-level MRR/ARR share (`KPI-001`, `KPI-002`).
- **Expected Output Columns:** `account_id`, `account_name`, `industry`, `country`, `channel_code`, `current_active_paid_subs`, `current_paid_seats`, `current_mrr_usd`, `current_arr_usd`, `pct_of_total_mrr`.
- **Business Interpretation:** Quantifies key-account concentration risk for executive account reviews.
- **Relevant Limitations:** Reflects active subscriptions as of `2024-12-31`.

---

## 3. Retention Queries (`Q11`–`Q15`)

### `Q11` — Monthly Customer Logo Churn vs. Subscription Churn Reconciliation
- **Business Question:** How do opening-base customer churn, subscription-level churn, and logged churn events compare month over month?
- **SQL Query:** See `[Q11]` (`marts.vw_customer_churn_monthly`).
- **KPI Definition:** `KPI-004` (Opening-Base Account Logo Churn) alongside Subscription Churn Rate and `fact_churn_event` counts (`DQ-003`).
- **Expected Output Columns:** `year_month`, `opening_paying_accounts`, `churned_paying_accounts`, `customer_churn_rate_pct`, `opening_accounts_with_sub_churn`, `opening_paid_subscriptions`, `churned_from_opening_paid_subs`, `subscription_churn_rate_pct`, `churn_events_logged`, `refund_amount_usd`.
- **Business Interpretation:** Demonstrates why subscription cancellations (`2.49%` in `2024-12`) must never be confused with full account logo churn (`0.00%` in `2024-12`).
- **Relevant Limitations:** Synthetic multi-subscription behavior causes `500/500` accounts to remain active at `2024-12`.

### `Q12` — Monthly Customer & Subscription Retention Rates
- **Business Question:** What percentage of the opening customer and subscription base is retained each month?
- **SQL Query:** See `[Q12]` (`marts.vw_customer_retention_monthly`).
- **KPI Definition:** `KPI-005` (`100% - Customer Churn Rate %`).
- **Expected Output Columns:** `year_month`, `opening_paying_accounts`, `retained_opening_accounts`, `customer_retention_rate_pct`, `opening_paid_subscriptions`, `subscription_retention_rate_pct`.
- **Business Interpretation:** Confirms exact mathematical complement to churn on the identical opening base.
- **Relevant Limitations:** Undefined (`NULL`) in `2023-01` where opening base is `0`.

### `Q13` — Net Revenue Retention (NRR) vs. Gross Revenue Retention (GRR) Trend
- **Business Question:** How effectively does expansion revenue offset contraction and churn within the opening customer cohort?
- **SQL Query:** See `[Q13]` (`marts.vw_net_revenue_retention_monthly` + `marts.vw_gross_revenue_retention_monthly`).
- **KPI Definition:** `KPI-009` (NRR) and `KPI-010` (GRR), strictly excluding new and reactivated MRR.
- **Expected Output Columns:** `year_month`, `opening_paying_accounts`, `opening_mrr_usd`, `cohort_expansion_mrr_usd`, `cohort_contraction_mrr_usd`, `cohort_churned_mrr_usd`, `nrr_pct`, `grr_pct`, `expansion_lift_pct_pts`.
- **Business Interpretation:** `GRR` stays high (`98.07%` in `2024-12`) while `NRR` (`114.21%`) reflects strong multi-subscription/seat expansion (`+16.14` percentage points lift).
- **Relevant Limitations:** Partial subscription cancellations within retained accounts appear under `cohort_contraction_mrr_usd`.

### `Q14` — Cohort Logo Retention & Net Dollar Retention Curves (`M+0` to `M+12`)
- **Business Question:** Which monthly customer cohorts retain logos and expand dollar MRR best over 3, 6, and 12 months?
- **SQL Query:** See `[Q14]` (`marts.vw_cohort_retention_matrix`).
- **KPI Definition:** `KPI-005` and `KPI-009` anchored on each customer's `first_paid_month`.
- **Expected Output Columns:** `cohort_year_month`, `cohort_size`, `m0_logo_pct`, `m3_logo_pct`, `m6_logo_pct`, `m12_logo_pct`, `m3_nrr_pct`, `m6_nrr_pct`, `m12_nrr_pct`.
- **Business Interpretation:** Reveals cohort durability and long-term net dollar compounding across 2023 vs. 2024 cohorts.
- **Relevant Limitations:** Newer cohorts (e.g., `2024-06`+) have `NULL` at `M+12` because observation ends `2024-12-31`.

### `Q15` — Churn Event Reasons, Refunds & Qualitative Feedback Missingness
- **Business Question:** What are the primary cancellation reasons and refund amounts recorded in `fact_churn_event`?
- **SQL Query:** See `[Q15]` (`marts.fact_churn_event`).
- **KPI Definition:** Operational churn diagnostics and refund leakage (`KPI-016` refund component).
- **Expected Output Columns:** `reason_code`, `churn_event_count`, `distinct_accounts`, `total_refund_usd`, `avg_refund_usd`, `reactivation_events`, `missing_feedback_count`.
- **Business Interpretation:** Ranks cancellation drivers (`features`, `support`, `budget`, `unknown`, `competitor`, `pricing`) and refund exposure.
- **Relevant Limitations:** `148 / 600` (`24.67%`) rows have `NULL` `feedback_text` (`DQ-006`), and `fact_churn_event` lacks `subscription_id` (`DQ-003`).

---

## 4. Support Queries (`Q16`–`Q18`)

### `Q16` — Support Ticket Volume, SLA Times, Escalations & CSAT by Priority
- **Business Question:** How do ticket volume, response/resolution SLAs, escalation rates, and CSAT differ by priority?
- **SQL Query:** See `[Q16]` (`marts.vw_support_ticket_analysis`).
- **KPI Definition:** Operational support SLA & CSAT (weighted across non-null ratings per `DQ-005`).
- **Expected Output Columns:** `priority`, `total_tickets`, `escalated_tickets`, `escalation_rate_pct`, `weighted_first_resp_min`, `weighted_resolution_hrs`, `csat_rated_tickets`, `csat_response_rate_pct`, `weighted_avg_csat`.
- **Business Interpretation:** Evaluates whether `urgent`/`high` tickets meet faster first-response and resolution SLAs than `medium`/`low`.
- **Relevant Limitations:** `satisfaction_score` is `NULL` in `825 / 2,000` (`41.25%`) tickets and observed scores span only `3–5` (`DQ-005`).

### `Q17` — Support Ticket Burden & SLA Metrics by Customer Industry
- **Business Question:** Which customer industries generate the most support requests per account?
- **SQL Query:** See `[Q17]` (`marts.dim_customer` + `marts.fact_support_ticket`).
- **KPI Definition:** Support intensity per account and industry CSAT.
- **Expected Output Columns:** `industry`, `total_accounts`, `total_tickets`, `tickets_per_account`, `escalated_tickets`, `avg_resolution_hours`, `csat_rated_tickets`, `avg_satisfaction_score`.
- **Business Interpretation:** Identifies support-heavy verticals needing specialized technical enablement.
- **Relevant Limitations:** `8` of `500` accounts have `0` tickets (`LEFT JOIN` preserves all 500 accounts).

### `Q18` — Support Burden Comparison: Accounts With vs. Without Churned Subscriptions
- **Business Question:** Do accounts with churned subscriptions experience higher ticket frequency, escalations, or lower CSAT?
- **SQL Query:** See `[Q18]` (`marts.vw_customer_health_360`).
- **KPI Definition:** Descriptive correlation check between support load and `has_churned_subscription_flag`.
- **Expected Output Columns:** `has_churned_subscription_flag`, `account_count`, `avg_tickets_per_account`, `avg_high_urgent_tickets`, `avg_escalated_tickets`, `avg_resolution_hours`, `avg_csat_score`.
- **Business Interpretation:** Tests whether ticket burden differentiates churn-prone accounts prior to Day 4 predictive modeling.
- **Relevant Limitations:** Correlation across lifetime aggregates does not establish causal pre-churn timing without windowing.

---

## 5. Product Usage Queries (`Q19`–`Q22`)

### `Q19` — Top 15 Features by Usage Volume and Error Rate
- **Business Question:** Which product features drive the highest adoption and which exhibit the highest error rates?
- **SQL Query:** See `[Q19]` (`marts.vw_feature_usage_analysis`).
- **KPI Definition:** Product adoption and error rate per 100 feature uses.
- **Expected Output Columns:** `feature_name`, `is_beta_feature`, `total_usage_events`, `in_window_events`, `out_of_window_events`, `distinct_accounts`, `total_usage_count`, `total_usage_hours`, `total_error_count`, `error_rate_per_100_uses`.
- **Business Interpretation:** Surfaces high-volume core features and high-error features for engineering triage.
- **Relevant Limitations:** Includes all `25,000` events (`42` colliding `source_usage_id` rows resolved via `usage_sk`, `DQ-001`; `19,432` out-of-window timestamps flagged, `DQ-002`).

### `Q20` — Beta vs. Standard Feature Adoption & Reliability Comparison
- **Business Question:** How do beta features compare with standard features on usage intensity and error rate?
- **SQL Query:** See `[Q20]` (`marts.vw_feature_usage_analysis`).
- **KPI Definition:** Aggregated beta vs. GA telemetry reliability.
- **Expected Output Columns:** `is_beta_feature`, `feature_count`, `total_events`, `total_usage_count`, `total_usage_hours`, `total_errors`, `error_rate_per_100_uses`.
- **Business Interpretation:** Assesses stability risks of beta rollout across customer accounts.
- **Relevant Limitations:** Synthetic telemetry timestamps frequently precede subscription `start_date` (`DQ-002`).

### `Q21` — Product Telemetry Window Audit (`DQ-002` Sensitivity)
- **Business Question:** What share of feature usage telemetry falls within vs. outside subscription active dates?
- **SQL Query:** See `[Q21]` (`marts.fact_feature_usage_daily`).
- **KPI Definition:** Data-quality sensitivity breakdown (`in_window`, `before_start`, `after_end`).
- **Expected Output Columns:** `dq_usage_window_status`, `is_within_sub_window`, `event_rows`, `pct_of_events`, `total_usage_count`, `total_error_count`.
- **Business Interpretation:** Prevents analysts from unknowingly discarding `77.73%` (`19,432 / 25,000`) of telemetry via naive date-range joins.
- **Relevant Limitations:** Confirms `DQ-002` synthetic sampling artifact must be accounted for in Day 4 churn models.

### `Q22` — Product Engagement & Error Exposure vs. Subscription Churn History
- **Business Question:** Do accounts with churned subscriptions differ in feature breadth, usage volume, or error exposure?
- **SQL Query:** See `[Q22]` (`marts.vw_customer_health_360`).
- **KPI Definition:** Account-level product engagement summary segmented by `has_churned_subscription_flag`.
- **Expected Output Columns:** `has_churned_subscription_flag`, `account_count`, `avg_distinct_features`, `avg_total_usage_count`, `avg_total_errors`, `avg_in_window_events`.
- **Business Interpretation:** Evaluates feature breadth and error exposure as candidate churn predictors for Day 4.
- **Relevant Limitations:** Aggregated at lifetime account grain due to `DQ-002` timestamp spread.
