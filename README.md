# RevOps360
### Enterprise Business Revenue, Customer & Sales Intelligence Platform

> **Project Status:** **Day 7 Complete & Browser-QA Verified (`PASS`)** — Modular React + TypeScript analytics dashboard (`frontend/`, 6 code-split pages wired to all `/api/v1` governed endpoints, live Chrome QA verified across 4 viewports with zero console errors, `npm run lint`/`build`/`test` passing `6 / 6`, and full Python regression suite passing `59 / 59`).

---

## 1. Project Overview

**RevOps360** is an end-to-end Business Intelligence and Revenue Operations analytics platform designed to unify SaaS subscription revenue, customer lifecycle behavior, churn & retention diagnostics, support operations, marketing attribution, and sales pipeline analytics into a single governed source of truth.

The platform demonstrates both **Data Engineering / Data Analyst** rigor (raw data profiling, medallion SQL warehouse modeling, reproducible Python analytics & forecasting) and **Business Analyst / BI** rigor (executive BRD, mathematically consistent SaaS KPI definitions, and stakeholder-aligned reporting).

---

## 2. Business Problem

B2B SaaS teams frequently suffer from fragmented revenue and customer metrics:
- **Recurring vs. Cash Confusion:** Contracted recurring revenue (MRR/ARR) is conflated with lump-sum invoice cash collections.
- **Inconsistent Churn Definitions:** Finance, Customer Success, and Analytics use conflicting denominators or mismatched account/subscription churn flags.
- **Siloed Customer Signals:** Support escalations, SLA delays, and product telemetry drops are rarely connected early enough to prevent churn.
- **Disconnected GTM Attribution & Forecasting:** Campaign spend, sales pipeline conversion, CLV, and 3-month revenue forecasts live in isolated spreadsheets.

RevOps360 solves these challenges through a governed PostgreSQL star schema, unified KPI layer, predictive analytics, and executive dashboards.

---

## 3. Key Features Planned

- **Three-Layer PostgreSQL Warehouse (`raw` -> `staging` -> `marts`):** Lossless ingestion, deterministic data-quality remediation, calendar date-spine expansion, and Kimball star-schema dimensions/facts.
- **Governed KPI Layer:** 16+ executive SaaS, retention, marketing, sales, and billing KPIs (MRR, ARR, MoM Growth, Logo Churn, Retention, NRR, GRR, ARPC, Expansion MRR, CLV, CAC, Campaign ROI, Win Rate, Sales Conversion, Sales Cycle, Invoiced Revenue).
- **Exploratory & Predictive Analytics (`analytics/`):** Cohort retention matrices, support-to-churn correlation, feature adoption diagnostics, 3-month MRR forecasting, and account churn risk scoring.
- **Power BI Executive Suite (`powerbi/`):** Multi-page executive, revenue waterfall, retention cohort, and customer health dashboards.
- **Web Analytics Portal (`backend/` + `frontend/`):** Planned API and interactive web UI exposing governed marts and forecasts.

---

## 4. Technology Stack

| Layer | Planned Technology |
| :--- | :--- |
| **Database & Warehouse** | PostgreSQL 15+, SQL (`raw`, `staging`, `marts` schemas & reporting views) |
| **Data Engineering & Analytics** | Python 3.12+, pandas, SQLAlchemy / psycopg, scikit-learn, statsmodels / Prophet |
| **Business Intelligence** | Power BI Desktop |
| **Backend API (Planned)** | Python (FastAPI) |
| **Frontend UI (Planned)** | React + TypeScript |
| **Infrastructure & DevOps** | Docker, Docker Compose, Git |

---

## 5. Architecture Overview

```text
+--------------------+     +-----------------------+     +------------------------+
|   data/raw/*.csv   | --> |  PostgreSQL: raw      | --> |  PostgreSQL: staging   |
| (Immutable Source) |     |  (Exact CSV Landing)  |     |  (DQ, Casts, Spine)    |
+--------------------+     +-----------------------+     +------------------------+
                                                                     |
                                                                     v
+--------------------+     +-----------------------+     +------------------------+
| Power BI / Web UI  | <-- |  marts.vw_* Views     | <-- |  PostgreSQL: marts     |
| & Python ML/Forecast|    |  (Governed KPI Layer) |     |  (Star Schema: dim/fact)|
+--------------------+     +-----------------------+     +------------------------+
```

For full entity-relationship diagrams and column-level mappings, see [database_design.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/schema/database_design.md).

---

## 6. Project Directory Structure

```text
RevOps360/
├── frontend/                   # Planned React analytics web portal
├── backend/                    # Planned FastAPI backend service
├── analytics/
│   ├── notebooks/              # Exploratory data analysis & modeling notebooks
│   ├── scripts/                # Production Python ETL, forecasting & churn scoring
│   ├── models/                 # Trained ML artifacts (gitignored where binary)
│   └── reports/                # Generated analytical summaries
├── database/
│   ├── migrations/             # Versioned SQL DDL migrations
│   ├── schema/                 # Database architecture & ERD docs
│   ├── views/                  # Governed KPI & reporting SQL views
│   └── seeds/                  # Static reference seeds (e.g., date/channel)
├── data/
│   ├── raw/                    # Immutable original source CSV files
│   ├── processed/              # Cleaned/intermediate tabular outputs
│   ├── synthetic/              # Clearly labeled synthetic extensions (if any)
│   └── documentation/          # Dataset inventory, quality report & source register
├── powerbi/
│   ├── dashboards/             # .pbix dashboard files
│   ├── datasets/               # Exported Power BI datasets/templates
│   └── screenshots/            # Dashboard visual documentation
├── docs/
│   ├── business-analysis/      # BRD.md & KPI_DICTIONARY.md
│   ├── architecture/           # Solution architecture artifacts
│   ├── requirements/           # ANALYTICS_REQUIREMENTS.md
│   ├── data-dictionary/        # Field-level metadata
│   └── reports/                # Phase & milestone reports
├── tests/                      # Automated DQ, SQL, and API tests
├── .gitignore
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 7. Dataset Information

### Primary Dataset (Acquired & Audited — Synthetic)
- **Source:** **RavenStack SaaS Subscription & Churn Dataset** (created by River @ Rivalytics; acquired via `tivonio/sql-churn-analysis`, MIT License, downloaded `2026-12-16`).
- **Classification:** Public **Synthetic** relational SaaS dataset (`2023-01-01` to `2024-12-31`).
- **Files in `data/raw/`:**
  - `ravenstack_accounts.csv` — 500 rows × 10 columns
  - `ravenstack_subscriptions.csv` — 5,000 rows × 14 columns
  - `ravenstack_churn_events.csv` — 600 rows × 9 columns
  - `ravenstack_support_tickets.csv` — 2,000 rows × 9 columns
  - `ravenstack_feature_usage.csv` — 25,000 rows × 8 columns

### Pending Supplementary Datasets
- **Invoices** (`SRC-006`), **Monthly Subscription History** (`SRC-007`, derivable in staging with caveats), **Marketing Campaigns & Spend** (`SRC-008`), and **Sales Opportunities** (`SRC-009`) are documented as **Pending** in [source_register.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/data/documentation/source_register.md).

See [dataset_inventory.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/data/documentation/dataset_inventory.md) and [data_quality_report.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/data/documentation/data_quality_report.md) for full profiling and anomaly findings.

---

## 8. Development Roadmap

| Phase | Scope | Status |
| :--- | :--- | :--- |
| **Day 1** | Workspace & Git init, raw dataset acquisition & quality profiling, BRD, KPI Dictionary, DB schema design, Analytics Requirements | **Completed** |
| **Day 2** | Local PostgreSQL 16 setup, DDL migrations (`raw`, `staging`, `marts`), Python ETL pipeline, DQ validation & Pytest suite | **Completed** |
| **Day 3** | Governed SQL KPI views (`19` views), `22` business queries, KPI reconciliation & Pytest suite | **Completed** |
| **Day 4** | Pre-analysis validation, EDA notebook, 3-month MRR forecasting, churn validation gate & heuristic risk scoring | **Completed** |
| **Day 5** | Power BI `.pbip`/TMDL semantic model, Power Query M, governed DAX measures, 5-page report & SQL reconciliation | **Completed (PBIP Ready for GUI Refresh)** |
| **Day 6** | FastAPI REST backend (`backend/`, `20` `/api/v1` endpoints, OpenAPI, CORS & Pytest API suite) | **Completed** |
| **Day 7** | Interactive React + TypeScript analytics dashboard (`frontend/`) consuming `/api/v1` & live browser QA | **Completed (Browser QA Passed)** |

---

## 9. Installation Prerequisites & Local PostgreSQL 16 Setup

- **Git** (`>= 2.40`)
- **Python** (`>= 3.11`) with `pandas`, `sqlalchemy`, `psycopg` (v3), `python-dotenv`, `pytest`
- **PostgreSQL 16** (local Windows service `postgresql-x64-16` on `localhost:5432` — primary Day 2 setup; Docker Compose in [docker-compose.yml](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docker-compose.yml) is an optional alternative if Docker Desktop is installed)
- **Node.js** (`>= 18 LTS`, for future `frontend/` React development)
- **Power BI Desktop** (Windows, for `.pbix` dashboards)

### Local PostgreSQL 16 Setup & Running the ETL Pipeline
1. Ensure the local PostgreSQL 16 service is running (`postgresql-x64-16` on `localhost:5432`).
2. Create the database and role in PostgreSQL (e.g., via `psql` or pgAdmin as `postgres`):
   ```sql
   CREATE USER revops360_user WITH PASSWORD 'CHANGE_ME_STRONG_PASSWORD';
   CREATE DATABASE revops360 OWNER revops360_user;
   GRANT ALL PRIVILEGES ON DATABASE revops360 TO revops360_user;
   ```
3. Copy `.env.example` to `.env` and populate `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `DATABASE_URL` (never commit `.env`; if your password contains `@` or other URI-reserved characters, URL-encode them inside `DATABASE_URL`—for example `%40`—while keeping the raw password in `POSTGRES_PASSWORD`):
   ```powershell
   Copy-Item .env.example .env
   ```
4. Run the idempotent ETL pipeline (applies any pending migrations, loads `raw`, transforms `staging`, loads `marts`, and computes DQ metrics):
   ```powershell
   python analytics/scripts/run_pipeline.py
   ```
5. Run the automated Pytest verification suite:
   ```powershell
   pytest -v
   ```

---

## 10. Core Documentation Links

- [Business Requirement Document (BRD)](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/business-analysis/BRD.md)
- [KPI Dictionary](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/business-analysis/KPI_DICTIONARY.md)
- [Database Design & ERD](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/schema/database_design.md)
- [Analytics Requirements](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/requirements/ANALYTICS_REQUIREMENTS.md)
- [Source Register](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/data/documentation/source_register.md)
- [Dataset Inventory](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/data/documentation/dataset_inventory.md)
- [Data Quality Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/data/documentation/data_quality_report.md)
- [Day 2 ETL Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/DAY_2_ETL_REPORT.md)
- [Day 2 Data Quality Summary](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/reports/data_quality_summary.md)
- [Day 3 SQL Analytics Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/DAY_3_SQL_ANALYTICS_REPORT.md)
- [Governed SQL Views Catalog](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/views/README.md)
- [Analytical SQL Queries Specification](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/ANALYTICAL_QUERIES.md)
- [Day 4 Analytics Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/reports/DAY_4_ANALYTICS_REPORT.md)
- [Forecasting Methodology & Backtests](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/FORECASTING_METHODOLOGY.md)
- [Churn Model Validation & Risk Scoring](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/CHURN_MODEL_VALIDATION.md)
- [EDA Jupyter Notebook](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/notebooks/01_revops360_eda.ipynb)
- [Day 5 Power BI Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/DAY_5_POWERBI_REPORT.md)
- [Power BI Project Guide](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/powerbi/README.md)
- [Backend API README](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/backend/README.md)
- [API Design Specification](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/architecture/API_DESIGN.md)
- [Day 6 Backend Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/DAY_6_BACKEND_REPORT.md)
- [Frontend Dashboard README](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/frontend/README.md)
- [Day 7 Frontend Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/DAY_7_FRONTEND_REPORT.md)
- [Day 7 Manual Browser QA Report](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/DAY_7_MANUAL_QA_REPORT.md)
