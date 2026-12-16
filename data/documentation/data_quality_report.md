# Data Quality Report — RevOps360

**Assessment Date:** `2026-12-16`  
**Scope:** All 5 RavenStack raw CSV files in `data/raw/` (33,100 total records).  
**Method:** Automated Python profiling across schema, completeness, uniqueness, referential integrity, temporal ordering, and cross-table business logic consistency.

---

## 1. Executive Quality Summary

| Dimension | Status | Key Findings |
| :--- | :--- | :--- |
| **Schema & Format Completeness** | Good | All 5 files parse cleanly as UTF-8 CSV with consistent headers and 0 exact duplicate rows. |
| **Referential Integrity (Foreign Keys)** | Pass | 0 orphan `account_id`s in `subscriptions`, `churn_events`, or `support_tickets`; 0 orphan `subscription_id`s in `feature_usage`. |
| **Primary Key Uniqueness** | **Action Required** | `feature_usage.usage_id` has **21 duplicate IDs** (collisions across different events). All other 4 tables have 100% unique primary keys. |
| **Missingness** | Moderate | `subscriptions.end_date` is null for 4,514 active rows (expected); `support_tickets.satisfaction_score` is missing in 825/2,000 rows (41.25%); `churn_events.feedback_text` is missing in 148/600 rows (24.67%). |
| **Cross-Table Business Consistency** | **Critical Findings** | Significant synthetic generation artifacts found: `usage_date` precedes `subscription.start_date` in 19,142 rows; `accounts.churn_flag` disagrees with `subscriptions.churn_flag` and `churn_events`; all 500 accounts hold 2–19 concurrent open subscriptions. |
| **Missing Domain Entities** | **Blocker for Full Scope** | No raw files exist yet for Invoices, Marketing Campaigns/Spend, or Sales Opportunities (documented as Pending). |

---

## 2. Detailed Data Quality Issues & Remediation Plan

### DQ-001 (High): Duplicate `usage_id` Keys in `ravenstack_feature_usage.csv`
- **Observation:** `usage_id` has only **24,979 unique values** across **25,000 rows** (21 duplicate IDs, e.g., `U-25b56c`, `U-662254`, `U-c878da`). Inspection confirms duplicate IDs belong to completely different `(subscription_id, usage_date, feature_name)` events — caused by 6-hex-character ID collisions during synthetic generation.
- **Additional Composite Collision:** `(subscription_id, usage_date, feature_name)` also has **3 duplicate combinations**.
- **Impact:** Loading `ravenstack_feature_usage.csv` into a PostgreSQL table with `usage_id` as `PRIMARY KEY` will fail with unique constraint violations.
- **Remediation (Staging):** Use an auto-incrementing surrogate key (`usage_sk`) or composite deterministic hash `(usage_id, subscription_id, usage_date, feature_name, row_number)` in `staging.stg_feature_usage`, and preserve `usage_id` as `source_usage_id`.

### DQ-002 (Critical): Out-of-Window Product Telemetry (`usage_date` vs Subscription Window)
- **Observation:** Out of 25,000 usage rows in `ravenstack_feature_usage.csv`:
  - **19,142 rows (76.6%)** have `usage_date < subscription.start_date`.
  - **290 rows (1.2%)** have `usage_date > subscription.end_date`.
- **Impact:** Joining `feature_usage` directly to monthly subscription snapshots (`fact_subscription_monthly`) by `usage_date BETWEEN start_date AND end_date` would discard ~77.7% of usage telemetry!
- **Remediation (Analytics & Staging):** Document this synthetic sampling artifact explicitly. For subscription-level behavioral churn models, aggregate usage at the `subscription_id` or `account_id` level rather than strictly filtering `usage_date` within `[start_date, end_date]`, or test sensitivity with both filtered and unfiltered aggregations.

### DQ-003 (Critical): Multi-Subscription Concurrency & Account/Subscription Churn Discrepancies
- **Observation:**
  1. Every single account (`500 / 500`) has **multiple open subscriptions** (`end_date IS NULL`), averaging **10.0 subscriptions per account** (min 2, max 19).
  2. `accounts.churn_flag = True` applies to **110 accounts**, whereas **312 accounts** have at least one churned subscription (`subscriptions.churn_flag = True`, 486 subscriptions total), and **352 accounts** appear in `churn_events.csv` (600 events total, up to 5 events per account).
  3. Cross-table mismatches:
     - **35 accounts** have `accounts.churn_flag = True` with **0 rows** in `churn_events.csv`.
     - **277 accounts** appear in `churn_events.csv` while `accounts.churn_flag = False` (only 61 total churn events have `is_reactivation = True`, so reactivation alone does not explain all 277).
     - **38 accounts** have `accounts.churn_flag = True` with **0 churned subscriptions** in `subscriptions.csv`.
     - **240 accounts** have `accounts.churn_flag = False` despite having **>= 1 churned subscription**.
  4. `churn_events.csv` has **no `subscription_id` column**, only `account_id`.
- **Impact:** Customer-level churn vs. subscription-level churn vs. churn-event counts yield completely different rates if definitions are mixed!
- **Remediation (KPI & Mart Design):**
  - Separate **Subscription Churn** (derived from `subscriptions.churn_flag` and `end_date` in `fact_subscription_monthly`) from **Account Churn** (account has 0 remaining active paid subscriptions at month-end, or explicit `churn_events` / `accounts.churn_flag`).
  - Document the exact canonical churn source in `KPI_DICTIONARY.md` and avoid joining `churn_events` directly to `subscriptions` without temporal/account aggregation.

### DQ-004 (Medium): Conflicting Upgrade and Downgrade Flags in `ravenstack_subscriptions.csv`
- **Observation:** **23 rows** in `ravenstack_subscriptions.csv` have **both** `upgrade_flag = True` AND `downgrade_flag = True` simultaneously.
- **Impact:** Categorizing expansion vs. contraction movements via raw boolean flags creates ambiguous double-counting if mutually exclusive logic is assumed.
- **Remediation (Staging):** Flag these 23 records with a `dq_flag_conflicting_movement = TRUE` indicator in `staging.stg_subscriptions` and compute true MRR expansion/contraction from month-over-month MRR deltas in `fact_subscription_monthly`.

### DQ-005 (Medium): High Missingness & Truncated Scale in `ravenstack_support_tickets.csv`
- **Observation:**
  1. `satisfaction_score` is missing in **825 of 2,000 rows (41.25%)**.
  2. Non-null `satisfaction_score` values are restricted exclusively to `{3, 4, 5}` — **zero scores of 1 or 2 exist**.
  3. `submitted_at` is date-only (`YYYY-MM-DD`) whereas `closed_at` includes timestamps (`YYYY-MM-DD HH:MM:SS`), creating minor precision differences vs. `resolution_time_hours` (within 24h for 100% of rows).
- **Impact:** CSAT averages (~3.98) are upward-biased/truncated compared to standard 1–5 CSAT distributions, and missingness must be excluded from denominators (do not impute 0).
- **Remediation:** Treat missing `satisfaction_score` as `NULL` (unrated) and report CSAT response rate (`58.75%`) alongside average score.

### DQ-006 (Low): Missing `feedback_text` in `ravenstack_churn_events.csv`
- **Observation:** `feedback_text` is missing in **148 of 600 rows (24.67%)**, while `reason_code` is 100% populated (including `unknown` for 95 rows).
- **Remediation:** Retain `NULL` in staging/marts; use `reason_code` as the primary structured churn-reason dimension and `feedback_text` for supplemental text categorization.

### DQ-007 (Verified Rules — No Defect Found)
- **Pricing Integrity:** For 100% of non-trial subscriptions (`4,222` rows), `mrr_amount = seats * unit_price` (`Basic = $19`, `Pro = $49`, `Enterprise = $199`), and for 100% of trial subscriptions (`778` rows), `mrr_amount = 0`.
- **ARR Integrity:** `arr_amount = mrr_amount * 12` holds for **100% (5,000/5,000)** of subscriptions.
- **Subscription Date Ordering:** `end_date < start_date` occurs **0 times**; `start_date < account.signup_date` occurs **0 times**; `churn_flag=True` always has non-null `end_date` and `churn_flag=False` always has null `end_date`.
- **Ticket Date Ordering:** `closed_at < submitted_at` occurs **0 times**.
- **Churn Date Ordering:** `churn_date < account.signup_date` occurs **0 times**.

---

## 3. Missing Data Entities Blocking Full Platform Scope

Per Phase 2 governance, no synthetic data was invented to fill missing entities. The following gaps affect downstream phases until raw/approved supplementary data is supplied:

1. **Invoices (`invoices.csv`)** — No invoice-level billing dates, payment statuses, taxes, or discounts exist. `fact_invoice` schema is designed with pending source mappings (`TBD`).
2. **Marketing Campaigns (`marketing_campaigns.csv`)** — No campaign spend, impressions, clicks, or UTM campaign IDs exist. `CAC` and `Campaign ROI` cannot be computed from current raw files alone.
3. **Sales Opportunities (`sales_opportunities.csv`)** — No CRM pipeline stages, deal amounts, close dates, or sales reps exist. `Opportunity Win Rate`, `Sales Conversion Rate`, and `Average Sales Cycle` cannot be computed from current raw files alone.
4. **Monthly Subscription History (`subscription_monthly_history.csv`)** — Not provided as a separate raw snapshot file, though a monthly grain can be generated in `staging`/`marts` by expanding `ravenstack_subscriptions.csv` across a calendar month spine (`2023-01` to `2024-12`).
