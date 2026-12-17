# RevOps360 Power BI Business Intelligence Suite (`powerbi/`)

This directory contains the governed **Power BI Project (`.pbip`)** semantic model (TMDL), 5-page report specification (PBIR-Legacy JSON), Power Query M scripts, DAX measure library, and PostgreSQL reconciliation benchmarks.

---

## Contents

| Path | Description |
| :--- | :--- |
| [RevOps360.pbip](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/dashboards/RevOps360.pbip) | Power BI Project entry file linking SemanticModel & Report (Power BI Desktop `2.155+`) |
| `powerbi/dashboards/RevOps360.SemanticModel/` | TMDL semantic model (`database.tmdl`, `model.tmdl`, `expressions.tmdl`, `relationships.tmdl`, `tables/*.tmdl`) |
| `powerbi/dashboards/RevOps360.Report/` | `definition.pbir` + 5-page `report.json` layout |
| `powerbi/datasets/power_query_m/*.pq` | Standalone, documented Power Query M scripts targeting `PostgreSQL.Database("localhost:5432", "revops360")` |
| [revops360_dax_measures.dax](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/datasets/revops360_dax_measures.dax) | Complete DAX measure definitions organized into `01_Revenue`–`05_Data_Quality` |
| [dax_reconciliation_reference.csv](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/datasets/dax_reconciliation_reference.csv) | Exact PostgreSQL 16 benchmark values for every DAX measure |

---

## How to Open, Connect, and Refresh in Power BI Desktop

1. Ensure the local `postgresql-x64-16` service is running on `localhost:5432` and the `revops360` warehouse is loaded (`python analytics/scripts/run_pipeline.py` & `python analytics/scripts/apply_views.py`).
2. Open [RevOps360.pbip](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/dashboards/RevOps360.pbip) in **Power BI Desktop** (installed version `2.155.756.0` with bundled Npgsql).
3. When prompted for PostgreSQL credentials, choose **Database** authentication, enter your `revops360_user` credentials from `.env` (stored locally by Power BI Desktop, never committed to Git), and click **Refresh**.
4. Optionally export a compiled `.pbix` and save visual captures into `powerbi/screenshots/`.

---

## Model Governance & Excluded Objects

- **Excluded Pending Tables:** `marts.fact_invoice`, `marts.fact_campaign_daily`, and `marts.fact_opportunity` (`0` rows; `SRC-006`, `SRC-008`, `SRC-009` pending).
- **Excluded Pre-Aggregated Views:** `vw_executive_kpi_monthly`, `vw_mrr_monthly`, `vw_arr_trends`, `vw_revenue_by_plan`, `vw_revenue_by_region`, `vw_customer_churn_monthly`, `vw_customer_retention_monthly`, `vw_net_revenue_retention_monthly`, `vw_gross_revenue_retention_monthly`, and `vw_customer_segmentation` are intentionally omitted from the interactive star schema to prevent duplicate-path aggregation conflicts; they serve as PostgreSQL reconciliation references.
- **Disallowed Fields:** Never use `DimCustomer[raw_account_churn_flag]` as the canonical churn KPI (`DQ-003`) or `FactFeatureUsageDaily[source_usage_id]` as a unique key (`DQ-001`).
