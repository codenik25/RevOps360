# Governed SQL Views (`database/views/`) — RevOps360

This directory contains the version-controlled PostgreSQL analytical view layer (`marts.vw_*`) serving as the **single source of truth** for business KPIs, BI dashboards, Python modeling, and downstream APIs.

---

## Execution Order & Files

| Order | SQL File | Views Defined | Primary Domain |
|---:|---|---|---|
| 1 | [01_base_account_monthly_mrr.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/01_base_account_monthly_mrr.sql) | `vw_account_monthly_mrr` | Base account-month MRR waterfall & opening/closing paying flags |
| 2 | [02_revenue_and_growth_views.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/02_revenue_and_growth_views.sql) | `vw_mrr_monthly`, `vw_arr_trends`, `vw_revenue_growth_monthly`, `vw_expansion_contraction_monthly`, `vw_revenue_by_plan`, `vw_revenue_by_region` | MRR, ARR, growth, expansion/contraction, plan & region revenue |
| 3 | [03_retention_churn_and_nrr_views.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/03_retention_churn_and_nrr_views.sql) | `vw_customer_churn_monthly`, `vw_customer_retention_monthly`, `vw_net_revenue_retention_monthly`, `vw_gross_revenue_retention_monthly`, `vw_executive_kpi_monthly` | Logo churn vs. sub churn, retention, NRR, GRR & executive scorecard |
| 4 | [04_customer_cohorts_acquisition_clv_views.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/04_customer_cohorts_acquisition_clv_views.sql) | `vw_customer_acquisition_monthly`, `vw_cohort_retention_matrix`, `vw_customer_lifetime_value`, `vw_customer_segmentation` | Acquisition trends, cohort retention curves, Gross Revenue CLV & segmentation |
| 5 | [05_operations_product_usage_views.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/05_operations_product_usage_views.sql) | `vw_feature_usage_analysis`, `vw_support_ticket_analysis`, `vw_customer_health_360` | Product feature telemetry, support SLAs/CSAT & Customer 360 |

---

## View Grain & KPI Mapping Catalog

| View Name (`marts.*`) | Grain | Key KPIs Served |
| :--- | :--- | :--- |
| `vw_account_monthly_mrr` | `(customer_sk, snapshot_month_end)` — `12,000` rows (`500 × 24`) | Foundation for `KPI-001`–`KPI-005`, `KPI-008`–`KPI-010`, `KPI-015` |
| `vw_mrr_monthly` | `year_month` (`24` rows) | `KPI-001` (MRR), `KPI-002` (ARR), `KPI-008` (ARPC) |
| `vw_arr_trends` | `year_month` (`24` rows) | `KPI-002` (ARR), MoM / QoQ / YoY ARR growth |
| `vw_revenue_growth_monthly` | `year_month` (`24` rows) | `KPI-003` (MoM MRR Growth Rate & 3M rolling average) |
| `vw_expansion_contraction_monthly` | `year_month` (`24` rows) | `KPI-015` (Expansion MRR), Contraction, Churn & Waterfall reconciliation |
| `vw_revenue_by_plan` | `(year_month, plan_tier, billing_frequency)` (`140` rows) | `KPI-001` & `KPI-002` by tier/billing cadence |
| `vw_revenue_by_region` | `(year_month, country)` (`168` rows) | `KPI-001`, `KPI-002`, `KPI-008` by country |
| `vw_customer_churn_monthly` | `year_month` (`24` rows) | `KPI-004` (Opening-Base Logo Churn) + Subscription Churn (`DQ-003`) |
| `vw_customer_retention_monthly` | `year_month` (`24` rows) | `KPI-005` (`100% - Logo Churn %`) + Subscription Retention % |
| `vw_net_revenue_retention_monthly` | `year_month` (`24` rows) | `KPI-009` (NRR strictly on opening paying base) |
| `vw_gross_revenue_retention_monthly` | `year_month` (`24` rows) | `KPI-010` (GRR strictly on opening paying base, `<= 100%`) |
| `vw_executive_kpi_monthly` | `year_month` (`24` rows) | Unified monthly executive scorecard |
| `vw_customer_acquisition_monthly` | `(year_month, channel_code)` (`120` rows) | Signups, new paying logos & trial-to-paid proxy (`KPI-012` proxy) |
| `vw_cohort_retention_matrix` | `(cohort_year_month, months_since_first_paid)` (`300` rows) | `KPI-005` & `KPI-009` by first-paid monthly cohort |
| `vw_customer_lifetime_value` | `(segment_type, segment_value)` (`21` rows) | `KPI-007` (Gross Revenue CLV, Sub-Implied CLV & Realized MRR) |
| `vw_customer_segmentation` | `(industry, country, initial_plan_tier, channel_code)` (`235` rows) | Latest-month segment counts, seats, MRR & ARPC |
| `vw_feature_usage_analysis` | `(feature_name, is_beta_feature)` (`80` rows) | Feature adoption, error rate, `DQ-001` & `DQ-002` transparency |
| `vw_support_ticket_analysis` | `(year_month, priority)` (`96` rows) | Ticket volume, escalations, SLA times & unimputed CSAT (`DQ-005`) |
| `vw_customer_health_360` | `customer_sk` (`500` rows) | Account-level 360 across revenue, churn, support & usage |

---

## Commands to Apply and Verify Views

```powershell
# Apply or refresh all 5 view scripts idempotently
python analytics/scripts/apply_views.py

# Run full Pytest warehouse, KPI reconciliation, and query suite
pytest -v
```
