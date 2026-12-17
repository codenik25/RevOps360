# Day 2 ETL Implementation Report — RevOps360

**Report Date:** `2026-12-16`  
**Target Database:** Local PostgreSQL `16.14` (`postgresql-x64-16` on `localhost:5432`, database `revops360`, role `revops360_user`)  
**Status:** **Completed & Verified** (`15 / 15` Pytest tests passing; idempotency verified)

---

## 1. Environment & Incident Investigation Summary

- **Infrastructure Switch (Docker -> Local PostgreSQL 16):** Docker / Docker Compose is not installed on the host workstation. Per stakeholder authorization, the pipeline targets the native Windows PostgreSQL 16 service (`postgresql-x64-16`) via environment variables in `.env` (`POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`).
- **Root Cause of `19:13` PostgreSQL Interruption:** Immediately after migrations `001`–`005` applied, the `postgresql-x64-16` service terminated abnormally. Inspection of PostgreSQL WAL logs (`postgresql-2026-12-16_201959.log`: *"database system was interrupted; last known up at 2026-12-16 19:10:50 IST"*) and Windows System Event Logs (`2026-12-16 19:13:01`, Event ID `2004`, `Microsoft-Windows-Resource-Exhaustion-Detector`) confirmed a **host virtual-memory exhaustion event** (`explorer.exe`, `chrome.exe`, `mysqld.exe`, followed by `dwm.exe` memory allocation failure at `19:14:05`), rather than a PostgreSQL SQL/migration fault. After service restart at `20:19:59`, PostgreSQL completed automatic WAL recovery (`redo done at 0/1EF4A530`) cleanly.
- **`.env` URI Observation:** Raw password values containing `@` cause URI parsing errors if `DATABASE_URL` is unencoded (`failed to resolve host '...@localhost'`). The ETL uses `sqlalchemy.engine.URL.create(...)` and `psycopg.connect(...)` keyword arguments from `POSTGRES_*` variables, avoiding URI ambiguity while preserving zero hardcoded credentials.

---

## 2. Database Migrations & Tables Created

All 5 version-controlled SQL migrations in `database/migrations/` exist, are SHA-256 checksum-tracked in `public.schema_migrations`, and were verified against `information_schema` and `pg_indexes` (with 0 re-execution errors on subsequent runs):

| Migration File | Objects Created | Status |
| :--- | :--- | :--- |
| [001_create_schemas.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/migrations/001_create_schemas.sql) | Schemas: `raw`, `staging`, `marts` | Verified & Recorded |
| [002_create_raw_tables.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/migrations/002_create_raw_tables.sql) | `raw.ravenstack_accounts`, `raw.ravenstack_subscriptions`, `raw.ravenstack_churn_events`, `raw.ravenstack_support_tickets`, `raw.ravenstack_feature_usage` | Verified & Recorded |
| [003_create_staging_tables.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/migrations/003_create_staging_tables.sql) | `staging.stg_accounts`, `staging.stg_subscriptions`, `staging.stg_subscription_monthly`, `staging.stg_churn_events`, `staging.stg_support_tickets`, `staging.stg_feature_usage` | Verified & Recorded |
| [004_create_mart_tables.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/migrations/004_create_mart_tables.sql) | Dimensions: `dim_date`, `dim_channel`, `dim_plan`, `dim_customer`; Facts: `fact_subscription_monthly`, `fact_support_ticket`, `fact_churn_event`, `fact_feature_usage_daily`, `fact_invoice`, `fact_campaign_daily`, `fact_opportunity` | Verified & Recorded |
| [005_create_indexes.sql](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/migrations/005_create_indexes.sql) | 14 analytical B-Tree indexes across `staging` and `marts` (41 total indexes/constraints across warehouse schemas) | Verified & Recorded |

*(Plus `public.schema_migrations` for repeatable migration state tracking.)*

---

## 3. ETL Modules Implemented (`analytics/scripts/`)

| Module | Responsibility |
| :--- | :--- |
| [config.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/config.py) | Loads `.env` safely via `python-dotenv`, builds SQLAlchemy `Engine` and `psycopg` connections without exposing credentials, configures structured logging. |
| [migrations.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/migrations.py) | Inspects `public.schema_migrations` and `information_schema` / `pg_indexes`, records pre-existing migration objects without blind re-execution, and applies only pending migrations. |
| [extract_raw.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/extract_raw.py) | Reads `data/raw/*.csv` as lossless strings (`dtype=str, keep_default_na=False`) and bulk-loads `raw.*` tables via `psycopg` `COPY` inside transactions. |
| [transform_staging.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/transform_staging.py) | Applies strict type casting (including `.0` float-formatted integer strings in `support_tickets`), preserves `NULL`s, sets `DQ-001`–`DQ-007` flags, and expands `stg_subscription_monthly`. |
| [load_marts.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/load_marts.py) | Populates `dim_date` (`2023-01-01` to `2026-12-31`), `dim_channel`, `dim_plan`, `dim_customer`, and the 4 active fact tables from `staging.*` with full FK integrity. |
| [run_pipeline.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/run_pipeline.py) | CLI orchestrator supporting full run or `--skip-migrations`, plus post-load DQ SQL audit collection. |

---

## 4. Rows Ingested Per Table

| Schema | Table | Source / Grain | Rows Loaded |
| :--- | :--- | :--- | ---: |
| `raw` | `raw.ravenstack_accounts` | `ravenstack_accounts.csv` | 500 |
| `raw` | `raw.ravenstack_subscriptions` | `ravenstack_subscriptions.csv` | 5,000 |
| `raw` | `raw.ravenstack_churn_events` | `ravenstack_churn_events.csv` | 600 |
| `raw` | `raw.ravenstack_support_tickets` | `ravenstack_support_tickets.csv` | 2,000 |
| `raw` | `raw.ravenstack_feature_usage` | `ravenstack_feature_usage.csv` | 25,000 |
| `staging` | `staging.stg_accounts` | Account grain | 500 |
| `staging` | `staging.stg_subscriptions` | Subscription grain | 5,000 |
| `staging` | `staging.stg_subscription_monthly` | Subscription × month spine (`2023-01`–`2024-12`) | 29,192 |
| `staging` | `staging.stg_churn_events` | Churn event grain | 600 |
| `staging` | `staging.stg_support_tickets` | Ticket grain | 2,000 |
| `staging` | `staging.stg_feature_usage` | Usage event grain (`usage_sk` surrogate PK) | 25,000 |
| `marts` | `marts.dim_date` | Daily calendar (`2023-01-01`–`2026-12-31`) | 1,461 |
| `marts` | `marts.dim_channel` | Acquisition channels | 5 |
| `marts` | `marts.dim_plan` | `(plan_tier, billing_frequency, is_trial_plan)` | 18 |
| `marts` | `marts.dim_customer` | Customer master | 500 |
| `marts` | `marts.fact_subscription_monthly` | Subscription × month | 29,192 |
| `marts` | `marts.fact_support_ticket` | Support ticket | 2,000 |
| `marts` | `marts.fact_churn_event` | Churn event | 600 |
| `marts` | `marts.fact_feature_usage_daily` | Feature usage event | 25,000 |
| `marts` | `marts.fact_invoice` | Schema-reserved (`SRC-006` Pending) | 0 |
| `marts` | `marts.fact_campaign_daily` | Schema-reserved (`SRC-008` Pending) | 0 |
| `marts` | `marts.fact_opportunity` | Schema-reserved (`SRC-009` Pending) | 0 |

---

## 5. Rejected or Flagged Records

- **Rejected Records:** `0` across all 5 source files (100% of 33,100 source records preserved from `raw` through `marts`).
- **Flagged Records:** See [data_quality_summary.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/reports/data_quality_summary.md) for the full breakdown (`42` colliding `usage_id` rows, `19,432` out-of-window telemetry rows, `400` accounts with cross-source churn-flag discrepancies, `23` simultaneous upgrade+downgrade subscriptions, `825` null CSAT rows, `148` null churn feedback rows, `0` pricing/ARR errors).

---

## 6. Automated Test Results (`pytest -v`)

Executed after the final code edit against live PostgreSQL `16.14`:
- **Command:** `pytest -v`
- **Outcome:** **`15 passed in 17.34s`** (`0` failed, `0` skipped)
- **Test File:** [test_etl_warehouse.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/tests/test_etl_warehouse.py)
  - 5 parameterized CSV-to-`raw` 1:1 count tests
  - `staging` and `marts` row-count parity
  - 4-fact referential integrity FK checks (`0` orphans)
  - Explicit assertions for `DQ-001` through `DQ-007`
  - Date/numeric PostgreSQL column type and boundary checks
  - End-to-end idempotency test (`run_pipeline(skip_migrations=False)` re-executed, `0` migrations re-applied, `5` skipped, identical pre/post row counts)

---

## 7. Remaining Blockers

1. **Pending Supplementary Datasets (`SRC-006`, `SRC-008`, `SRC-009`):** `marts.fact_invoice`, `marts.fact_campaign_daily`, and `marts.fact_opportunity` remain empty (`0` rows) until invoice, marketing campaign spend, and CRM opportunity sources are supplied.
2. **Host Virtual Memory Pressure:** Windows logged low virtual memory (`Event ID 2004`) at `19:13:01` with `chrome.exe`, `explorer.exe`, and `mysqld.exe` active; closing unused background services or increasing the Windows pagefile is recommended before heavy Day 4 ML workloads.
3. **`.env` URI Encoding Note:** Ensure `@` inside `DATABASE_URL` is encoded as `%40` if any third-party tool reads `DATABASE_URL` directly.

---

## 8. Exact Commands to Run the Pipeline & Tests

```powershell
# 1. Run full idempotent ETL (checks migrations, loads raw -> staging -> marts)
python analytics/scripts/run_pipeline.py

# 2. Resume directly from raw ingestion (skip migration check)
python analytics/scripts/run_pipeline.py --skip-migrations

# 3. Execute automated Pytest verification suite
pytest -v
```
