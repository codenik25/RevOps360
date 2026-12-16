# Business Requirement Document (BRD)
## RevOps360 — Enterprise Business Revenue, Customer & Sales Intelligence Platform

| Document Control | Value |
| :--- | :--- |
| **Project Name** | RevOps360 |
| **Document Version** | 1.0 (Day 1 Baseline) |
| **Date** | 2026-12-16 |
| **Authors** | Senior Data Engineer, Business Analyst & Solution Architect |
| **Status** | Draft for Day 1 Stakeholder Review |

---

## 1. Executive Summary

**RevOps360** is an end-to-end enterprise Business Intelligence (BI) and Revenue Operations analytics platform designed to unify SaaS subscription revenue, customer lifecycle behavior, churn & retention analytics, customer support health, sales pipeline conversion, and marketing attribution into a single governed source of truth.

Today, B2B SaaS organizations struggle with fragmented operational silos across billing/subscriptions, CRM pipelines, marketing platforms, and support desks. RevOps360 solves this by establishing a three-layer PostgreSQL analytical warehouse (`raw`, `staging`, `marts`), standardized executive KPI definitions, predictive churn and revenue forecasting models, and interactive executive dashboards (Power BI + full-stack web analytics layer).

On **Day 1**, RevOps360 has acquired and audited its primary relational SaaS dataset (**RavenStack**, 5 CSV tables, 33,100 rows covering 2023–2024 accounts, subscriptions, churn events, support tickets, and feature usage) while documenting pending source dependencies for invoices, marketing campaigns, and sales opportunities.

---

## 2. Business Background

A high-growth B2B SaaS organization operating across multiple plan tiers (`Basic`, `Pro`, `Enterprise`), global regions (`US`, `UK`, `IN`, `AU`, `DE`, `CA`, etc.), and acquisition channels (`organic`, `ads`, `event`, `partner`, `other`) accumulates critical operational signals across disparate systems:
- Subscription management & recurring billing (MRR, ARR, trials, seat expansions, upgrades/downgrades, billing frequency).
- Product telemetry (feature adoption, session duration, error rates, beta feature engagement).
- Customer support systems (ticket priority, first-response time, resolution time, escalations, CSAT).
- CRM & marketing attribution (pipeline stages, campaign spend, acquisition channel ROI).

Without an integrated Revenue Operations data platform, leadership relies on inconsistent spreadsheet exports, conflicting churn definitions across Finance and Customer Success, and reactive reporting rather than proactive retention and forecasting.

---

## 3. Problem Statement

Leadership currently lacks a unified, auditable analytics platform capable of answering core commercial and operational questions:
1. **Fragmented Revenue Visibility:** Recurring contracted revenue (MRR/ARR) and cash/invoiced billing are frequently conflated or tracked manually without month-over-month waterfall visibility (new, expansion, contraction, churned MRR).
2. **Inconsistent Churn & Retention Metrics:** Different teams calculate churn using incompatible denominators or mismatched event tables (as evidenced in Day 1 data profiling, where account-level flags, subscription-level expirations, and churn event logs diverge).
3. **Blind Spots in Customer Health:** Support ticket spikes, SLA delays, product usage drops, and error frequencies are not correlated with subscription renewal risk early enough for Customer Success intervention.
4. **Disconnected Go-to-Market Attribution:** Marketing spend, CAC, campaign ROI, and sales pipeline drop-off rates cannot be traced cleanly through to customer lifetime value (CLV) and net revenue retention (NRR).
5. **No Forward-Looking Forecast:** Finance and Executive leadership lack standardized 3-month recurring revenue projections and account-level churn risk scoring.

---

## 4. Business Objectives

| Objective ID | Business Objective | Target Impact |
| :--- | :--- | :--- |
| **OBJ-01** | Establish a single source of truth for recurring SaaS revenue (MRR, ARR, NRR, GRR) separate from invoice cash revenue. | Eliminate metric discrepancies across Finance, Sales, and CS. |
| **OBJ-02** | Deliver automated cohort retention and churn driver diagnostics across plan tiers, industries, and regions. | Identify high-churn segments and reduce preventable logo/revenue churn. |
| **OBJ-03** | Connect support operations and product usage telemetry to customer retention outcomes. | Enable proactive Customer Success playbooks for at-risk accounts. |
| **OBJ-04** | Integrate marketing attribution and sales pipeline funnel analytics (once supplementary feeds are onboarded). | Improve CAC efficiency, campaign ROI, and sales stage conversion. |
| **OBJ-05** | Provide 3-month revenue forecasting and machine-learning churn risk scoring. | Support executive planning, cash flow visibility, and retention prioritization. |

---

## 5. Project Scope

### In Scope
1. **Data Engineering & Warehouse Layer:** PostgreSQL relational warehouse with `raw`, `staging`, and `marts` (star schema) layers, automated data quality validation, and deduplication/reconciliation rules.
2. **Governed Business Logic & KPI Layer:** Standardized KPI Dictionary (`KPI_DICTIONARY.md`) implemented in SQL mart views so all downstream tools consume identical formulas.
3. **Exploratory & Predictive Analytics:** Python analytics notebooks/scripts covering cohort retention, correlation between support/usage and churn, churn risk classification, and 3-month MRR forecasting.
4. **BI Dashboards & Reporting:** Power BI executive, revenue, customer health, sales, and marketing dashboards connected to the `marts` schema.
5. **Web Analytics Application:** Backend API + interactive frontend portal exposing governed RevOps360 metrics, filters, and forecasts (planned for later implementation phases).

---

## 6. Out of Scope

1. **Real-Time Transactional Processing (OLTP):** RevOps360 will not replace production billing, CRM, or ticketing systems, nor process live payments/invoices.
2. **Automated Customer Outreach Execution:** RevOps360 surfaces churn risk scores and CS insights, but will not directly send automated emails or modify CRM deal stages without external workflow integration.
3. **Fabrication of Unavailable Enterprise Data:** Missing operational feeds (invoices, marketing campaign spend, sales opportunities) will not be fabricated as real company data; any future simulation must be explicitly segregated in `data/synthetic/` if approved.
4. **GAAP Revenue Recognition / Tax Accounting:** Financial reporting follows SaaS operational MRR/ARR analytics conventions, not statutory general ledger accounting or tax compliance.

---

## 7. Stakeholders

| Role | Primary Interests & Decisions Supported | Key Deliverables Consumed |
| :--- | :--- | :--- |
| **Chief Executive Officer (CEO)** | Company-wide ARR trajectory, NRR/GRR health, market segment growth, 3-month outlook. | Executive Overview Dashboard, Forecast Reports |
| **Chief Financial Officer (CFO)** | MRR/ARR waterfalls, recurring vs. invoiced revenue reconciliation, CAC payback, CLV:CAC, refund leakage. | Financial Revenue & Retention Marts, KPI Dictionary |
| **Sales Manager** | Pipeline stage drop-off, opportunity win rates, sales cycle duration, expansion/upgrade velocity. | Sales Pipeline Dashboard, Conversion Analytics |
| **Marketing Manager** | Channel acquisition volume, CAC by channel, campaign ROI, trial-to-paid conversion by source. | Marketing Attribution & Channel ROI Views |
| **Customer Success Manager (CSM)** | At-risk accounts, churn reasons, ticket escalation impact, feature adoption & onboarding health. | Churn Risk Watchlist, Support & Usage Health Dashboard |
| **Data Analyst** | Clean star-schema marts, documented anomalies, reproducible SQL & Python exploratory analyses. | `marts` Schema, `ANALYTICS_REQUIREMENTS.md` |
| **Business Analyst** | Traceability from business problems to KPI formulas, BRD acceptance, stakeholder sign-off. | `BRD.md`, `KPI_DICTIONARY.md` |
| **System Administrator** | Secure credential handling, Dockerized PostgreSQL deployment, backup/access controls, pipeline reliability. | `docker-compose.yml`, `.env.example`, ETL Runbooks |

---

## 8. Business Requirements

| ID | Business Requirement | Priority | Linked Objective |
| :--- | :--- | :--- | :--- |
| **BR-001** | The platform shall establish a single governed definition for all core revenue, retention, sales, and marketing KPIs across all reports and UI views. | Must Have | OBJ-01 |
| **BR-002** | The platform shall strictly separate contracted recurring revenue (MRR/ARR) from billed/invoiced cash revenue and refund adjustments. | Must Have | OBJ-01 |
| **BR-003** | The platform shall track monthly subscription movements (New, Expansion, Contraction, Churned, Reactivated MRR) at a consistent monthly grain. | Must Have | OBJ-01, OBJ-02 |
| **BR-004** | The platform shall measure customer and revenue churn by plan tier, industry, country, billing frequency, and acquisition channel using an explicit opening base. | Must Have | OBJ-02 |
| **BR-005** | The platform shall quantify the relationship between customer support burden (ticket volume, priority, SLA times, CSAT, escalations), product usage, and churn propensity. | Must Have | OBJ-03 |
| **BR-006** | The platform shall support cohort retention analysis grouped by signup month and initial plan tier. | Should Have | OBJ-02 |
| **BR-007** | The platform shall measure marketing channel effectiveness (CAC, Campaign ROI) and sales funnel efficiency (Win Rate, Conversion Rate, Sales Cycle) once corresponding data feeds are onboarded. | Should Have | OBJ-04 |
| **BR-008** | The platform shall generate a 3-month forward MRR forecast and account-level churn risk scores with explainable risk drivers. | Should Have | OBJ-05 |
| **BR-009** | The platform shall preserve raw source datasets immutably and maintain full lineage and data quality auditability from `raw` to `marts`. | Must Have | OBJ-01 |

---

## 9. Functional Requirements

| ID | Functional Requirement | Linked BR | Data Dependency |
| :--- | :--- | :--- | :--- |
| **FR-001** | Ingest raw CSV datasets into the PostgreSQL `raw` schema without mutating source files in `data/raw/`. | BR-009 | `SRC-001`–`SRC-005` |
| **FR-002** | Apply deterministic cleansing and surrogate keying in `staging`, including resolving duplicate `usage_id` collisions (`DQ-001`) and flagging conflicting `upgrade_flag`/`downgrade_flag` records (`DQ-004`). | BR-009 | `SRC-002`, `SRC-005` |
| **FR-003** | Generate a monthly calendar spine and expand active subscriptions into `marts.fact_subscription_monthly` to compute opening/closing MRR and logo counts. | BR-003, BR-004 | `SRC-002` |
| **FR-004** | Provide reconciled customer-level and subscription-level churn views, explicitly separating `accounts.churn_flag`, `subscriptions.churn_flag`, and `churn_events` (`DQ-003`). | BR-004 | `SRC-001`, `SRC-002`, `SRC-003` |
| **FR-005** | Aggregate support ticket metrics (volume, priority mix, escalations, first response time, resolution time, non-null CSAT) per account and month in `marts.fact_support_ticket`. | BR-005 | `SRC-004` |
| **FR-006** | Aggregate product feature usage metrics (active features, usage count, duration, error rate, beta adoption) per subscription and account, accounting for out-of-window synthetic timestamps (`DQ-002`). | BR-005 | `SRC-005` |
| **FR-007** | Expose SQL mart views and API endpoints for all 15+ documented KPIs with filtering by date range, plan tier, industry, country, and referral channel. | BR-001, BR-002 | `marts` schema |
| **FR-008** | Support ingestion and mart integration for `fact_invoice`, `fact_campaign_daily`, and `fact_opportunity` when `SRC-006`, `SRC-008`, and `SRC-009` datasets are provided. | BR-002, BR-007 | Pending (`SRC-006`, `SRC-008`, `SRC-009`) |
| **FR-009** | Run Python analytics scripts to compute cohort retention matrices, 3-month MRR forecasts, and account churn risk probabilities, storing outputs in `analytics/reports/` and `marts`. | BR-006, BR-008 | `marts` schema |
| **FR-010** | Deliver interactive Power BI dashboards and a web UI displaying executive KPIs, churn diagnostics, and forecast trends. | BR-001, BR-008 | `marts` schema |

---

## 10. Non-Functional Requirements

| ID | Category | Non-Functional Requirement | Target / Standard |
| :--- | :--- | :--- | :--- |
| **NFR-001** | **Data Accuracy & Integrity** | Referential integrity constraints and automated reconciliation tests must verify 0 orphan keys and 100% KPI parity between SQL marts and dashboards. | 0 unexplained variance between SQL views and BI visuals |
| **NFR-002** | **Auditability & Lineage** | Every staging and mart table must trace back to documented raw sources; synthetic vs. real data must be explicitly tagged. | 100% field lineage documented in schema docs |
| **NFR-003** | **Performance** | Analytical mart queries powering dashboards and API endpoints must return aggregated results efficiently using indexed star-schema tables. | < 2 seconds for standard dashboard filter queries |
| **NFR-004** | **Security & Secrets Management** | Database credentials, API keys, and environment secrets must never be committed to Git; `.env` must remain gitignored and `.env.example` placeholder-only. | 0 committed secrets |
| **NFR-005** | **Reproducibility & Portability** | Database and analytics workflows must run consistently on Windows/Linux using containerized PostgreSQL (`docker-compose.yml`) and pinned Python dependencies. | Single-command local DB & pipeline bootstrap |
| **NFR-006** | **Maintainability & Modularity** | SQL transformations, Python analytics, backend services, and documentation must follow modular directory boundaries and version-controlled migrations. | Clean separation across `database/`, `analytics/`, `backend/`, `frontend/` |

---

## 11. Key Performance Indicators

All KPIs governed by RevOps360 are formally specified in [KPI_DICTIONARY.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/business-analysis/KPI_DICTIONARY.md). Core executive KPIs include:
- **Revenue & Growth:** Monthly Recurring Revenue (MRR), Annual Recurring Revenue (ARR), MRR Growth Rate, Average Revenue Per Customer (ARPC), Customer Expansion Revenue.
- **Retention & Churn:** Customer Churn Rate (Logo Churn), Customer Retention Rate, Net Revenue Retention (NRR), Gross Revenue Retention (GRR), Customer Lifetime Value (CLV).
- **Sales & Marketing (Pending Full Source Feeds):** Customer Acquisition Cost (CAC), Campaign ROI, Sales Conversion Rate, Opportunity Win Rate, Average Sales Cycle.

---

## 12. Business Constraints

1. **Source Data Availability:** Current Day 1 raw data covers SaaS accounts, subscriptions, churn events, support tickets, and feature usage (`2023-01-01` to `2024-12-31`). Invoices, marketing campaigns/spend, and sales opportunities are not yet available (`Pending`).
2. **Synthetic Dataset Characteristics:** The RavenStack dataset exhibits synthetic generation patterns (e.g., multiple open subscriptions per account, out-of-window usage dates, missing CSAT below 3), requiring documented analytical rules rather than naive joins.
3. **No Live Production Integrations:** Phase 1–2 operates on batch CSV ingestion rather than live SaaS webhook streaming.
4. **Phased Delivery Cadence:** Day 1 covers initialization, data audit, requirements, KPI governance, and architecture design; implementation proceeds only after Day 1 approval.

---

## 13. Assumptions

1. All monetary amounts in `ravenstack_subscriptions.csv` (`mrr_amount`, `arr_amount`) and `ravenstack_churn_events.csv` (`refund_amount_usd`) are denominated in **USD**.
2. Subscription `mrr_amount` represents normalized monthly recurring value even when `billing_frequency = 'annual'` (verified by `arr_amount = mrr_amount * 12` across 100% of rows).
3. Trial subscriptions (`is_trial = True`, `mrr_amount = 0`) are excluded from paying customer counts when computing ARPC, paying logo churn, and recurring revenue metrics unless explicitly labeled as trial conversion metrics.
4. Supplementary datasets (`SRC-006`, `SRC-008`, `SRC-009`) will either be sourced with compatible `account_id`/`channel` keys or scoped as clearly labeled synthetic/modular extensions in a later phase.

---

## 14. Risks

| Risk ID | Risk Description | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- | :--- |
| **RSK-001** | **Ambiguous Churn Metrics:** Divergent churn flags across `accounts`, `subscriptions`, and `churn_events` (`DQ-003`) could mislead stakeholders. | High | High | Define explicit, separate KPIs for Logo Churn vs. Subscription Churn in `KPI_DICTIONARY.md` and reconcile in `staging`. |
| **RSK-002** | **Blocked Marketing & Sales KPIs:** Missing campaign spend and CRM opportunity data (`SRC-008`, `SRC-009`) prevents computing CAC, Campaign ROI, and Win Rate. | High | Medium | Mark dependent tables/KPIs as `Pending` in Day 1 docs; design extensible star-schema tables (`fact_campaign_daily`, `fact_opportunity`) ready for Day 2+ onboarding. |
| **RSK-003** | **Misleading Behavioral Correlation:** Out-of-window `feature_usage` timestamps (`DQ-002`) could distort time-windowed churn features. | High | Medium | Aggregate usage telemetry at subscription/account grain with sensitivity flags rather than relying strictly on `usage_date` window joins. |
| **RSK-004** | **Duplicate Key Failures in ETL:** 21 duplicate `usage_id`s in `feature_usage.csv` (`DQ-001`) will crash naive primary key loads. | High | High | Load `raw` without strict PK enforcement on `usage_id` and generate surrogate keys in `staging`. |
| **RSK-005** | **CSAT Bias:** 41.25% missingness and absence of scores 1–2 in `support_tickets.csv` (`DQ-005`) may understate support dissatisfaction. | Medium | Medium | Report response coverage alongside CSAT and include objective operational metrics (`escalation_flag`, `resolution_time_hours`). |

---

## 15. Expected Business Outcomes

1. **Unified Executive Visibility:** Leadership gains a single, trustworthy view of MRR, ARR, NRR, GRR, and cohort retention.
2. **Faster Churn Intervention:** Customer Success identifies high-risk accounts using combined support escalation, usage drop, and plan signals.
3. **Standardized Analytical Assets:** Reusable SQL data marts, documented KPIs, and reproducible Python models reduce ad-hoc analyst effort.
4. **Portfolio & Enterprise Readiness:** Complete traceability from raw data audit to warehouse schema, analytics plan, and BI delivery.

---

## 16. Project Success Criteria

| Criteria ID | Success Criterion | Verification Method |
| :--- | :--- | :--- |
| **SC-001** | 100% of raw files are profiled with documented schema, quality findings, and provenance before pipeline implementation. | Approved `dataset_inventory.md`, `data_quality_report.md`, `source_register.md` |
| **SC-002** | At least 15 core SaaS, Sales, and Marketing KPIs are mathematically defined with zero ambiguity between recurring and invoiced revenue. | Approved `KPI_DICTIONARY.md` |
| **SC-003** | Three-layer PostgreSQL architecture (`raw`, `staging`, `marts`) maps every available source field and cleanly isolates `TBD`/pending entities. | Approved `database_design.md` |
| **SC-004** | Downstream analytics plan covers >= 20 business questions mapped to SQL logic, KPIs, and visualizations. | Approved `ANALYTICS_REQUIREMENTS.md` |
| **SC-005** | (Future Phases) All automated tests pass, Power BI / web dashboards reconcile 100% to `marts` SQL queries, and churn/forecast models meet baseline validation thresholds. | Automated `tests/` suite & UAT sign-off |
