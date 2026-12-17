# Day 3 SQL Analytics & KPI Views Report — RevOps360

**Report Date:** `2026-12-17`  
**Target Database:** PostgreSQL `16.14` (`revops360` on `localhost:5432`)  
**Status:** **Completed & Verified** (`19` governed SQL views, `22` documented SQL queries, `23 / 23` Pytest tests passing)

---

## 1. Phase 1 — Database & Integrity Verification

Verified prior to Day 3 changes:
- **PostgreSQL 16.14** running (`postgresql-x64-16`), all 5 migration files (`001`–`005`) recorded in `public.schema_migrations` with `100%` SHA-256 checksum parity (`db_match = True`).
- **Source CSV Integrity:** `git diff data/raw/` is empty; all `raw`, `staging`, and `marts` row counts match Day 2 baselines (`500` accounts, `5,000` subscriptions, `29,192` subscription-months, `600` churn events, `2,000` support tickets, `25,000` feature usage events).

---

## 2. Phase 2 & 4 — KPI Reconciliation & Customer Churn Logic

All SQL formulas were reconciled directly against [KPI_DICTIONARY.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/business-analysis/KPI_DICTIONARY.md) before view deployment:

1. **Strict Recurring vs. Invoiced Separation:** All views measure normalized contracted recurring MRR/ARR from `marts.fact_subscription_monthly` (`is_trial = FALSE`, `is_active_at_month_end = TRUE`). Trial subscriptions (`778` rows, `mrr_amount_usd = 0`) are excluded from paying MRR, ARPC, and paying account counts. No invoiced revenue (`SRC-006`) is mixed in.
2. **Multi-Subscription Account Churn Governance (`DQ-003`):**
   - Accounts hold `2–19` concurrent subscriptions (`4,514 / 5,000` subscriptions remain open).
   - **Customer (Logo) Churn (`KPI-004`):** Defined strictly on the **opening paying base** at month-end $t-1$ (`opening_paid_subs_count > 0`) where the account drops to `0` active paid subscriptions at month-end $t$ (`ending_paid_subs_count = 0`). Across 2023–2024, only `2` accounts drop to `0` active paid subscriptions (`2023-11` and `2024-09`, both later reactivating), keeping `500 / 500` accounts active at `2024-12`.
   - **Subscription Churn vs. Account Contraction:** When an account cancels one of its concurrent paid subscriptions while keeping others active (`137` accounts in `2024-12`), that cancelled subscription appears as `cancelled_sub_mrr_usd` / `subscription_churn_rate_pct` at the subscription grain (`2.49%` in `2024-12`) and as `contraction_mrr_usd` in the account-level MRR waterfall, preventing double counting and preserving exact waterfall arithmetic (`opening + new + reactivated + expansion - contraction - account_churned = ending`).
   - **Preserved Conflicting Flags:** `dim_customer.raw_account_churn_flag` (`110`), `has_churned_subscription_flag` (`312`), `has_churn_event_flag` (`352`), and `fact_churn_event` (`600`) remain preserved for auditability.
3. **NRR (`KPI-009`) & GRR (`KPI-010`):** Evaluated strictly on the opening paying cohort (`opening_mrr_usd > 0`), excluding `new_mrr_usd` and `reactivated_mrr_usd`. Verified `GRR <= 100.00%` and `GRR <= NRR` across all 23 post-baseline months.
4. **Gross Revenue CLV (`KPI-007`):** Gross Margin % is `TBD` (defaults to `100%`). Where segment strict monthly logo churn is `0.0000%` (e.g., `Pro` and `Basic` primary tiers), `gross_revenue_clv_logo_usd` returns `NULL` rather than fabricating a denominator; `sub_churn_implied_clv_usd` and empirical `avg_realized_cumulative_mrr_usd` are provided alongside it.

---

## 3. Implemented SQL Views (`database/views/`)

All **19 governed views** in schema `marts` are documented in [database/views/README.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/README.md) across 5 modular SQL files:
- `01_base_account_monthly_mrr.sql`: `vw_account_monthly_mrr` (`12,000` rows)
- `02_revenue_and_growth_views.sql`: `vw_mrr_monthly` (`24`), `vw_arr_trends` (`24`), `vw_revenue_growth_monthly` (`24`), `vw_expansion_contraction_monthly` (`24`), `vw_revenue_by_plan` (`140`), `vw_revenue_by_region` (`168`)
- `03_retention_churn_and_nrr_views.sql`: `vw_customer_churn_monthly` (`24`), `vw_customer_retention_monthly` (`24`), `vw_net_revenue_retention_monthly` (`24`), `vw_gross_revenue_retention_monthly` (`24`), `vw_executive_kpi_monthly` (`24`)
- `04_customer_cohorts_acquisition_clv_views.sql`: `vw_customer_acquisition_monthly` (`120`), `vw_cohort_retention_matrix` (`300`), `vw_customer_lifetime_value` (`21`), `vw_customer_segmentation` (`235`)
- `05_operations_product_usage_views.sql`: `vw_feature_usage_analysis` (`80`), `vw_support_ticket_analysis` (`96`), `vw_customer_health_360` (`500`)

---

## 4. Key Verified Metric Snapshots & Query Catalog

All **22 documented business SQL queries** (`Q01`–`Q22` across Revenue, Customer, Retention, Support, and Product Usage) are stored in [analytical_queries.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/analytical_queries.sql) and documented in [ANALYTICAL_QUERIES.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/ANALYTICAL_QUERIES.md).

### Observed Snapshot Benchmarks (`marts.vw_executive_kpi_monthly`)

| Month | Active Paying Accounts | Active Paid Subs | MRR (USD) | ARR (USD) | ARPC (USD) | MoM Growth % | Logo Churn % | Logo Retention % | Sub Churn % | NRR % | GRR % |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `2023-01` | 2 | 3 | \$4,684.00 | \$56,208.00 | \$2,342.00 | `NULL` | `NULL` | `NULL` | `NULL` | `NULL` | `NULL` |
| `2023-12` | 185 | 540 | \$1,262,113.00 | \$15,145,356.00 | \$6,822.23 | 24.35% | 0.00% | 100.00% | 0.46% | 114.73% | 98.22% |
| `2024-12` | 500 | 3,814 | \$10,159,608.00 | \$121,915,296.00 | \$20,319.22 | 20.08% | 0.00% | 100.00% | 2.49% | 114.21% | 98.07% |

- **Plan Mix (`2024-12`):** Enterprise Annual (`$3,792,741.00`, `37.33%`) and Enterprise Monthly (`$3,754,135.00`, `36.95%`) lead total MRR, followed by Pro Monthly (`9.90%`), Pro Annual (`9.05%`), Basic Monthly (`3.46%`), and Basic Annual (`3.31%`).
- **Regional Concentration (`2024-12`):** `US` contributes `$5,988,874.00` (`58.95%` of MRR, `291` accounts), followed by `IN` (`10.95%`), `UK` (`10.29%`), `AU` (`7.40%`), `FR` (`4.82%`), `CA` (`4.27%`), and `DE` (`3.33%`).
- **Churn Events (`600` events):** `features` (`114`, `$1,905.90` refunds), `support` (`104`, `$1,219.64`), `budget` (`104`, `$1,247.54`), `unknown` (`95`, `$1,742.39`), `competitor` (`92`, `$1,203.53`), `pricing` (`91`, `$1,333.25`).
- **Support Tickets (`2,000` tickets):** Average resolution `34.57–36.96` hours across priorities; `1,175` rated CSAT tickets (`825` `NULL`s preserved) averaging `3.93–4.02` (`3–5` scale).

---

## 5. Validation Results (`pytest -v`)

Executed after final SQL view and query edits against PostgreSQL `16.14`:
- **Command:** `pytest -v`
- **Outcome:** **`23 passed in 26.70s`** (`0` failed, `0` skipped)
  - `15` Day 2 ETL & DQ integrity tests ([test_etl_warehouse.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/tests/test_etl_warehouse.py))
  - `8` Day 3 view, grain, revenue reconciliation, waterfall algebra, KPI formula, NULL handling, and query-execution tests ([test_sql_analytics_views.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/tests/test_sql_analytics_views.py))

---

## 6. Unresolved Metric Limitations

1. **Pending Data Sources (`SRC-006`, `SRC-008`, `SRC-009`):** `CAC` (`KPI-006`), `Campaign ROI` (`KPI-011`), `Sales Conversion Rate` (`KPI-012` full CRM funnel), `Opportunity Win Rate` (`KPI-013`), `Average Sales Cycle` (`KPI-014`), and `Invoiced Revenue` (`KPI-016`) cannot be computed and were **not** fabricated.
2. **Gross Margin % (`TBD`):** `CLV` (`KPI-007`) reports Gross Revenue CLV (`100%` margin assumption).
3. **Synthetic Dataset Artifacts (`DQ-001`–`DQ-005`):** Out-of-window telemetry (`19,432 / 25,000` events), truncated CSAT scale (`3–5` only, `41.25%` null), and multi-subscription concurrency (`2–19` open subs/account) remain explicitly flagged rather than altered.

---

## 7. Execution & Testing Commands

```powershell
# Apply or refresh all governed SQL views in database/views/
python analytics/scripts/apply_views.py

# Run complete Day 2 + Day 3 verification test suite
pytest -v
```
