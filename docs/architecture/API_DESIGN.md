# RevOps360 API Design Specification (`/api/v1`)

**Version:** `1.0.0`  
**Base Prefix:** `/api/v1`  
**Single Source of Truth:** PostgreSQL 16 (`marts.*` governed views & tables)

---

## 1. Design Principles & Security Controls

1. **Governed KPI Consistency:** Every endpoint queries `marts.vw_*` views or identical `marts.fact_subscription_monthly` predicates (`is_trial = FALSE AND is_active_at_month_end = TRUE`).
2. **Parameterized SQL Only:** All filters (`start_date`, `end_date`, `plan`, `region`, `channel`, `priority`, `is_beta`) use SQLAlchemy `text(...)` bind parameters (`:param`), preventing SQL injection.
3. **Restricted CORS:** Allowed origins are controlled via `CORS_ORIGINS` env var (`http://localhost:5173,http://localhost:3000` default), restricted to `GET` and `OPTIONS` methods.
4. **Sanitized Errors:** Global exception handlers map `HTTPException`, `RequestValidationError`, and `SQLAlchemyError` to `{ "error": { "code": "...", "message": "..." } }` without exposing stack traces, credentials, or internal URIs.
5. **Explicit Governance Metadata:** Responses include `data_classification: "synthetic"`, `pending_kpis`, `clv_disclaimer` (100% Gross Margin `TBD`), and `is_calibrated_probability: false` on heuristic customer risk scores.

---

## 2. Endpoint Catalog (`20` Endpoints)

| Domain | Method & Path | Query Params | Source Table / View |
| :--- | :--- | :--- | :--- |
| **Health** | `GET /api/v1/health` | — | App settings |
| **Health** | `GET /api/v1/health/database` | — | `information_schema` |
| **Executive** | `GET /api/v1/executive/overview` | `start_date`, `end_date` | `marts.vw_executive_kpi_monthly` |
| **Executive** | `GET /api/v1/executive/trends` | `start_date`, `end_date` | `marts.vw_executive_kpi_monthly` + `forecast_results.json` |
| **Revenue** | `GET /api/v1/revenue/mrr` | `start_date`, `end_date`, `plan`, `region`, `channel`, `page`, `page_size` | `marts.vw_mrr_monthly` / `fact_subscription_monthly` |
| **Revenue** | `GET /api/v1/revenue/growth` | `start_date`, `end_date`, `page`, `page_size` | `marts.vw_revenue_growth_monthly` + `vw_arr_trends` |
| **Revenue** | `GET /api/v1/revenue/by-plan` | `start_date`, `end_date`, `plan`, `page`, `page_size` | `marts.vw_revenue_by_plan` |
| **Revenue** | `GET /api/v1/revenue/by-region` | `start_date`, `end_date`, `region`, `page`, `page_size` | `marts.vw_revenue_by_region` |
| **Revenue** | `GET /api/v1/revenue/movements` | `start_date`, `end_date`, `region`, `channel`, `page`, `page_size` | `marts.vw_expansion_contraction_monthly` / `vw_account_monthly_mrr` |
| **Customers** | `GET /api/v1/customers/summary` | `region`, `channel` | `marts.vw_customer_health_360` + `vw_customer_lifetime_value` |
| **Customers** | `GET /api/v1/customers/acquisition` | `start_date`, `end_date`, `channel`, `page`, `page_size` | `marts.vw_customer_acquisition_monthly` |
| **Customers** | `GET /api/v1/customers/segments` | `plan`, `region`, `channel`, `page`, `page_size` | `marts.vw_customer_segmentation` |
| **Customers** | `GET /api/v1/customers/health` | `region`, `channel`, `risk_tier`, `page`, `page_size` | `marts.vw_customer_health_360` + `customer_risk_scores.csv` |
| **Retention** | `GET /api/v1/retention/overview` | `start_date`, `end_date`, `page`, `page_size` | `vw_net_revenue_retention_monthly` + `vw_gross_revenue_retention_monthly` + `vw_customer_retention_monthly` |
| **Retention** | `GET /api/v1/retention/cohorts` | `start_date`, `end_date`, `page`, `page_size` | `marts.vw_cohort_retention_matrix` |
| **Retention** | `GET /api/v1/retention/churn` | `start_date`, `end_date`, `page`, `page_size` | `marts.vw_customer_churn_monthly` + `fact_churn_event` |
| **Operations** | `GET /api/v1/operations/support` | `start_date`, `end_date`, `priority`, `page`, `page_size` | `marts.vw_support_ticket_analysis` |
| **Operations** | `GET /api/v1/operations/feature-usage` | `is_beta`, `page`, `page_size` | `marts.vw_feature_usage_analysis` |
| **Data Quality** | `GET /api/v1/data-quality/summary` | — | Live `raw` / `staging` / `marts` DQ counts + `churn_validation_gate.json` |
| **Data Quality** | `GET /api/v1/data-quality/issues` | `severity`, `page`, `page_size` | Documented `DQ-001`–`DQ-008` catalog |

---

## 3. Example Responses

### `GET /api/v1/executive/overview` (Truncated Snapshot)
```json
{
  "as_of_month": "2024-12",
  "snapshot_kpis": {
    "snapshot_month_end": "2024-12-31",
    "year_month": "2024-12",
    "active_paying_accounts": 500,
    "active_paid_subscriptions": 3814,
    "mrr_usd": 10159608.0,
    "arr_usd": 121915296.0,
    "arpc_usd": 20319.22,
    "mom_mrr_growth_pct": 20.08,
    "customer_churn_rate_pct": 0.0,
    "customer_retention_rate_pct": 100.0,
    "subscription_churn_rate_pct": 2.49,
    "nrr_pct": 114.21,
    "grr_pct": 98.07
  },
  "data_classification": "synthetic"
}
```

### `GET /api/v1/revenue/mrr?start_date=2024-12-31&end_date=2024-01-01` (422 Error)
```json
{
  "error": {
    "code": "INVALID_DATE_RANGE",
    "message": "start_date cannot be after end_date."
  }
}
```
