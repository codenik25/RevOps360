# RevOps360
### Enterprise Business Revenue, Customer & Sales Intelligence Platform

> **Project Status:** **Day 1 Complete** — Project initialization, raw dataset acquisition & quality profiling, Business Requirement Document (BRD), KPI Dictionary (16 KPIs), three-schema PostgreSQL warehouse design, and Analytics Requirements (22 business questions) are complete. Implementation begins in Day 2+ upon stakeholder approval.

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
| **Day 2** | PostgreSQL Docker bootstrap, DDL migrations (`raw`, `staging`, `marts`), CSV ingestion pipeline, automated DQ tests | Pending Approval |
| **Day 3** | `staging` & `marts` SQL transforms, `dim_date` & subscription monthly spine expansion, KPI reporting views (`vw_*`) | Pending |
| **Day 4** | Exploratory Data Analysis (EDA), cohort retention matrix, support/usage churn diagnostics, 3-month MRR forecast & churn risk model | Pending |
| **Day 5** | Power BI semantic model & dashboards (`powerbi/`), backend API & frontend UI (`backend/`, `frontend/`), end-to-end validation | Pending |

---

## 9. Installation Prerequisites

- **Git** (`>= 2.40`)
- **Python** (`>= 3.11`)
- **Docker & Docker Compose** (for containerized PostgreSQL 15+)
- **Node.js** (`>= 18 LTS`, for future `frontend/` React development)
- **Power BI Desktop** (Windows, for `.pbix` dashboards)

### Environment Setup (Placeholder Configuration)
1. Copy `.env.example` to `.env` and populate local credentials (never commit `.env`):
   ```powershell
   Copy-Item .env.example .env
   ```
2. (Day 2+) Start PostgreSQL via Docker Compose:
   ```powershell
   docker compose up -d postgres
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
