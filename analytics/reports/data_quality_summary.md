# Data Quality Summary (Post-ETL Verification) — RevOps360

**Verification Date:** `2026-12-16`  
**Verified Against:** PostgreSQL `16.14` (`revops360` database, `staging` & `marts` schemas)  
**Test Suite:** `pytest -v` (`15 / 15` passed)

---

## Summary of All Seven Documented DQ Issues

| Issue ID | Table(s) Affected | Rule & Handling Strategy | Verified Database Counts | Status |
| :--- | :--- | :--- | :--- | :--- |
| **`DQ-001`** | `staging.stg_feature_usage`, `marts.fact_feature_usage_daily` | Preserve all distinct events without dropping colliding `usage_id`s; assign `IDENTITY` surrogate PK `usage_sk`; preserve `source_usage_id`; set `dq_duplicate_usage_id_flag`. | Total rows: **25,000**<br>Unique `usage_sk`: **25,000**<br>Unique `source_usage_id`: **24,979**<br>Flagged collision rows: **42** (21 duplicate IDs) | Handled & Tested |
| **`DQ-002`** | `staging.stg_feature_usage`, `marts.fact_feature_usage_daily` | Preserve all telemetry rows outside `[start_date, end_date]` without silent deletion; annotate `is_within_sub_window` and `dq_usage_window_status`. | `in_window`: **5,568**<br>`before_start`: **19,142**<br>`after_end`: **290**<br>Total preserved: **25,000** | Handled & Tested |
| **`DQ-003`** | `staging.stg_accounts`, `marts.dim_customer` | Preserve `raw_account_churn_flag`, `subscriptions.churn_flag`, and `fact_churn_event`; add `has_churned_subscription_flag`, `has_churn_event_flag`, and `dq_churn_indicator_conflict_flag`. | `raw_account_churn_flag = TRUE`: **110**<br>`has_churned_subscription_flag = TRUE`: **312**<br>`has_churn_event_flag = TRUE`: **352**<br>`dq_churn_indicator_conflict_flag = TRUE`: **400 / 500** | Handled & Documented |
| **`DQ-004`** | `staging.stg_subscriptions`, `staging.stg_subscription_monthly`, `marts.fact_subscription_monthly` | Preserve both `upgrade_flag` and `downgrade_flag`; set `dq_conflicting_movement_flag = (upgrade_flag AND downgrade_flag)`. | Subscriptions flagged: **23** | Handled & Tested |
| **`DQ-005`** | `staging.stg_support_tickets`, `marts.fact_support_ticket` | Preserve missing `satisfaction_score` as SQL `NULL` (no zero/mean imputation); enforce `CHECK (satisfaction_score BETWEEN 1 AND 5)` when non-null. | `satisfaction_score IS NULL`: **825 / 2,000** (41.25%) | Handled & Tested |
| **`DQ-006`** | `staging.stg_churn_events`, `marts.fact_churn_event` | Preserve missing `feedback_text` as SQL `NULL`. | `feedback_text IS NULL`: **148 / 600** (24.67%) | Handled & Tested |
| **`DQ-007`** | `staging.stg_subscriptions` | Verify `mrr_amount_usd = seats * unit_price` (`Basic=$19`, `Pro=$49`, `Enterprise=$199`), trial `mrr_amount_usd = 0`, and `arr_amount_usd = mrr_amount_usd * 12`. | Invalid pricing rows: **0 / 5,000**<br>Invalid ARR rows: **0 / 5,000** | Verified (100% Pass) |

---

## Chosen Analytical Definitions (Governance for `DQ-003`)

Because raw account-level `churn_flag` (`110` accounts), subscription-level `churn_flag` (`312` accounts / `486` subscriptions), and `churn_events` (`352` accounts / `600` events) disagree across `400` of `500` accounts:
1. **Customer (Logo) Churn (`KPI-004`):** Evaluated in Day 3+ reporting views from `marts.fact_subscription_monthly` using the **opening paying base** (an account holding $\ge 1$ active non-trial subscription at month $t-1$ that drops to `0` active non-trial subscriptions at month $t$).
2. **Subscription Churn:** Evaluated directly from `churned_in_month_flag = TRUE` in `marts.fact_subscription_monthly`.
3. **Churn Event & Refund Diagnostics:** Evaluated from `marts.fact_churn_event` for `reason_code`, `refund_amount_usd`, and `is_reactivation` breakdowns without assuming 1:1 parity with `dim_customer.raw_account_churn_flag`.

---

## Verification Commands

```powershell
python analytics/scripts/run_pipeline.py
pytest -v
```
