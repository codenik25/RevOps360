# Day 5 Power BI Semantic Model & Executive Dashboard Report — RevOps360

**Report Date:** `2026-12-17`  
**Power BI Desktop Detected:** `2.155.756.0 (26.06)` with bundled `ADO.NET Providers\Npgsql\Npgsql.dll`  
**Warehouse Source:** PostgreSQL `16.14` (`localhost:5432`, database `revops360`, schema `marts`)  
**Status:** **Semantic Model, M Queries, DAX Library, 5-Page PBIP Report & Reconciliation Suite Complete** (`.pbix` live GUI refresh & screenshots require interactive credential entry in Power BI Desktop).

---

## 1. Phase 1 — Data Connection & Schema Validation

All `marts` base tables (`11`) and views (`19`) were inspected via `information_schema.columns` before modeling:
- **Dimensions Selected:** `DimDate` (`marts.dim_date`, `1,461` rows), `DimCustomer` (`marts.dim_customer`, `500`), `DimPlan` (`marts.dim_plan`, `18`), `DimChannel` (`marts.dim_channel`, `5`).
- **Facts & Governed Views Selected:** `FactSubscriptionMonthly` (`marts.fact_subscription_monthly`, `29,192`), `VwAccountMonthlyMRR` (`marts.vw_account_monthly_mrr`, `12,000`), `FactSupportTicket` (`marts.fact_support_ticket`, `2,000`), `FactFeatureUsageDaily` (`marts.fact_feature_usage_daily`, `25,000`), `FactChurnEvent` (`marts.fact_churn_event`, `600`), `VwCustomerHealth360` (`marts.vw_customer_health_360`, `500`, `1:1` with `DimCustomer`), plus two **disconnected** analytical tables (`VwCohortRetentionMatrix`, `300` rows; `VwCustomerLifetimeValue`, `21` rows).
- **Views & Tables Explicitly Excluded from Semantic Model:**
  - Empty pending tables: `marts.fact_invoice`, `marts.fact_campaign_daily`, `marts.fact_opportunity` (`0` rows).
  - Pre-aggregated monthly/summary views (`vw_executive_kpi_monthly`, `vw_mrr_monthly`, `vw_arr_trends`, `vw_revenue_by_plan`, `vw_revenue_by_region`, `vw_customer_churn_monthly`, `vw_customer_retention_monthly`, `vw_net_revenue_retention_monthly`, `vw_gross_revenue_retention_monthly`, `vw_customer_segmentation`) — excluded from relationships to prevent mixed-grain errors and used instead for PostgreSQL reconciliation.
  - Disallowed fields: `DimCustomer[raw_account_churn_flag]` (conflicting `DQ-003` source flag), `FactFeatureUsageDaily[source_usage_id]` (non-unique due to `DQ-001` collisions; hidden surrogate `usage_sk` is key).

---

## 2. Phase 2 — Star-Schema Semantic Model & Relationship Rules

Implemented in TMDL inside `powerbi/dashboards/RevOps360.SemanticModel/` with `discourageImplicitMeasures` enabled and `DimDate` set to `dataCategory: Time`:

| Relationship (`From -> To`) | Cardinality | Status | Purpose / Ambiguity Prevention |
| :--- | :--- | :--- | :--- |
| `FactSubscriptionMonthly[snapshot_month_key]` -> `DimDate[date_key]` | `*:1` | **Active** | Primary revenue & subscription snapshot date axis |
| `VwAccountMonthlyMRR[snapshot_month_key]` -> `DimDate[date_key]` | `*:1` | **Active** | Account MRR movements, NRR, GRR & logo churn date axis |
| `FactSupportTicket[submitted_date_key]` -> `DimDate[date_key]` | `*:1` | **Active** | Ticket volume & SLA trend date axis |
| `FactSupportTicket[closed_date_key]` -> `DimDate[date_key]` | `*:1` | *Inactive* | Optional `USERELATIONSHIP` by closure date |
| `FactFeatureUsageDaily[usage_date_key]` -> `DimDate[date_key]` | `*:1` | **Active** | Feature usage telemetry date axis |
| `FactChurnEvent[churn_date_key]` -> `DimDate[date_key]` | `*:1` | **Active** | Logged churn events & refund date axis |
| `DimCustomer[signup_month_key]` -> `DimDate[date_key]` | `*:1` | *Inactive* | Activated via `USERELATIONSHIP` for `[Customer Acquisition Trend]` without creating a date cycle |
| `Fact*` / `VwAccountMonthlyMRR[customer_sk]` -> `DimCustomer[customer_sk]` | `*:1` | **Active** | Conformed customer filter (`industry`, `country`, `account_id`) |
| `DimCustomer[channel_sk]` -> `DimChannel[channel_sk]` | `*:1` | **Active** | Single unambiguous channel path to all customer facts |
| `FactSubscriptionMonthly[channel_sk]` -> `DimChannel[channel_sk]` | `*:1` | *Inactive* | Prevents ambiguous double path (`DimChannel -> DimCustomer -> Fact` vs `DimChannel -> Fact`) |
| `FactSubscriptionMonthly[plan_sk]` & `FactFeatureUsageDaily[plan_sk]` -> `DimPlan[plan_sk]` | `*:1` | **Active** | Plan tier & billing cadence slicing |
| `DimCustomer[initial_plan_sk]` -> `DimPlan[plan_sk]` | `*:1` | *Inactive* | Prevents ambiguous path `DimPlan -> DimCustomer -> Fact` |
| `VwCustomerHealth360[customer_sk]` -> `DimCustomer[customer_sk]` | `1:1` | **Active** | Customer 360 cross-domain health slicing |

---

## 3. Phase 3 — DAX Measures & PostgreSQL Reconciliation

Full DAX definitions live in [revops360_dax_measures.dax](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/datasets/revops360_dax_measures.dax) and inside `RevOps360.SemanticModel/definition/tables/*.tmdl` across 5 display folders (`01_Revenue` through `05_Data_Quality`).

### Reconciled Benchmarks (`dax_reconciliation_reference.csv`)

| Measure | Reference Period | PostgreSQL 16 Verified Value | Governance Notes |
| :--- | :--- | ---: | :--- |
| `MRR` | `2024-12` | \$10,159,608.00 | Excludes `is_trial = TRUE`; semi-additive last snapshot |
| `ARR` | `2024-12` | \$121,915,296.00 | `MRR * 12` |
| `MoM MRR Growth %` | `2024-12` | 20.08% | Prior month-end `2024-11` (`$8,460,824.00`) |
| `New MRR` / `Expansion MRR` | `2024-12` | \$496,667.00 / \$1,365,101.00 | From `VwAccountMonthlyMRR` |
| `Contraction MRR` / `Churned MRR` | `2024-12` | \$162,984.00 / \$0.00 | Logo churn `0.00%` in `2024-12` |
| `ARPC` | `2024-12` | \$20,319.22 | `MRR / 500` active paying accounts |
| `Active Paying Customers` | `2024-12` | 500 | `is_ending_paying_account = TRUE` |
| `New Customers` / `Signups` | `24M Total` | 500 / 500 | `USERELATIONSHIP` on `signup_month_key` |
| `Customer Retention %` / `Account Logo Churn %` | `2024-12` | 100.00% / 0.00% | Opening-base definition |
| `Subscription Churn %` | `2024-12` | 2.49% | Kept separate from Account Logo Churn |
| `NRR %` / `GRR %` | `2024-12` | 114.21% / 98.07% | Opening cohort only; `GRR <= 100%` |
| `Gross Revenue CLV` (Overall Logo Basis) | `24M Overall` | \$46,886,600.15 | **100% Gross Margin assumption (`TBD`); not profit CLV** |
| `Cohort Retention %` (`M+12` Mean Logo) | `M+12` | 99.64% | From `VwCohortRetentionMatrix` |
| `Support Ticket Volume` | `All Time` | 2,000 | `1,077` pre-signup flagged on Page 5 |
| `Average Resolution Time` | `All Time` | 35.86 hrs | `FactSupportTicket` |
| `Average Satisfaction Score` | `All Time` | 3.98 | `58.75%` coverage (`825` NULLs preserved) |
| `Feature Usage Volume` | `All Time` | 250,525 | `19,432` out-of-window rows preserved & flagged |

---

## 4. Phase 4 — 5-Page Power BI Dashboard Structure (`RevOps360.Report/report.json`)

1. **Page 1: Executive Overview** — MRR, ARR, MoM MRR Growth %, NRR %, GRR %, Active Paying Customers cards + MRR trend, Revenue by Plan, Revenue by Region, and Monthly MRR Movements.
2. **Page 2: Revenue Intelligence** — New/Expansion/Contraction/Churned MRR & ARPC cards + MRR/ARR trend, Net New MRR waterfall, Plan × Billing Frequency mix, Region revenue, and Growth comparison combo chart.
3. **Page 3: Customer Intelligence** — Active Paying Customers, New Customers, Customer Retention %, Account Logo Churn %, Subscription Churn % cards + Acquisition vs New Paying Customers, Retention vs Logo Churn vs Sub Churn comparison, Industry segmentation, Cohort Retention matrix, and Gross Revenue CLV table.
4. **Page 4: Product & Support Intelligence** — Support Ticket Volume, Avg Resolution Time, Avg Satisfaction Score, CSAT Response Rate %, Feature Usage Volume cards + Usage trend, Feature adoption & error rate, Tickets by priority, SLA vs CSAT by priority, and Customer Health 360 table.
5. **Page 5: Data Quality & Limitations** — Prominent **Synthetic Data & Pending Sources Disclaimer** banner + live DQ cards (`400` conflicting churn accounts, `19,432` out-of-window usage events, `42` duplicate `usage_id` rows, `825` NULL CSAT tickets, `1,077` pre-signup tickets, `144` conflicting upgrade-downgrade sub-months) and audit summary notes.

---

## 5. Automated Verification & Remaining Manual GUI Steps

- **Pytest Verification (`tests/test_day5_powerbi_reconciliation.py`):** `4 passed in 3.20s` (validating `.pbip`/`.pbism`/`.pbir`/5-page `report.json`, TMDL star schema with zero ambiguous active paths, all required DAX measures present, prohibited KPIs absent, and 100% PostgreSQL reconciliation).
- **Remaining Interactive Power BI Desktop Step:** Open [RevOps360.pbip](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/dashboards/RevOps360.pbip) in Power BI Desktop, enter `revops360_user` credentials when prompted, click **Refresh**, save as `.pbix` if desired, and export screenshots to `powerbi/screenshots/`.
