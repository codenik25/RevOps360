# Source Register — RevOps360

This register documents all external and supplementary datasets tracked for the **RevOps360** platform, including provenance, licensing, synthetic status, file locations, and acquisition status as of **2026-12-16**.

> **Dataset Governance Rule:** Original source files in `data/raw/` are preserved untouched and never overwritten. All synthetic datasets are explicitly labeled as synthetic. Unavailable supplementary datasets are documented as **Pending**.

---

## 1. Acquired Datasets (Primary SaaS Dataset)

### Dataset Family: RavenStack SaaS Subscription & Churn Dataset (Synthetic)

- **Origin / Creator:** River @ Rivalytics (publicly distributed synthetic SaaS relational dataset simulating an AI-powered collaboration platform)
- **Acquisition Mirror Used:** `tivonio/sql-churn-analysis` (`https://github.com/tivonio/sql-churn-analysis/tree/main/data/raw`)
- **Dataset Classification:** **Synthetic** (documented public synthetic dataset generated for SaaS analytics, SQL engineering, and churn modeling)
- **License:** MIT License (`SPDX-License-Identifier: MIT`)
- **Download Date:** `2026-12-16`
- **Storage Directory:** `data/raw/`

| Source ID | Filename | Entity / Domain Covered | Size (Bytes) | Rows | Columns | License | Synthetic? | Status |
| :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- | :--- |
| `SRC-001` | `data/raw/ravenstack_accounts.csv` | Customers / Accounts | 36,148 | 500 | 10 | MIT | Yes (Synthetic) | Acquired & Inspected |
| `SRC-002` | `data/raw/ravenstack_subscriptions.csv` | Subscriptions & Plan Tiers | 432,565 | 5,000 | 14 | MIT | Yes (Synthetic) | Acquired & Inspected |
| `SRC-003` | `data/raw/ravenstack_churn_events.csv` | Churn Events & Refunds | 44,029 | 600 | 9 | MIT | Yes (Synthetic) | Acquired & Inspected |
| `SRC-004` | `data/raw/ravenstack_support_tickets.csv` | Customer Support Tickets | 143,597 | 2,000 | 9 | MIT | Yes (Synthetic) | Acquired & Inspected |
| `SRC-005` | `data/raw/ravenstack_feature_usage.csv` | Product Feature Usage Telemetry | 1,375,897 | 25,000 | 8 | MIT | Yes (Synthetic) | Acquired & Inspected |

---

## 2. Pending / Supplementary Business Datasets

The following business entities specified in the RevOps360 scope are **not included** in the RavenStack raw dataset and have not yet been acquired from a compatible source. Per project governance, they are marked **Pending** and no synthetic replacements have been fabricated on Day 1.

| Source ID | Target Entity | Expected Source / Placement | Gap & Dependency Impact | Status |
| :--- | :--- | :--- | :--- | :--- |
| `SRC-006` | **Invoices / Billing Ledger** (`invoices.csv`) | Billing system export or compatible public SaaS billing dataset -> `data/raw/` | Required to distinguish recognized/invoiced cash revenue (`fact_invoice`) from contracted recurring revenue (MRR/ARR). Currently only `mrr_amount`, `arr_amount`, `billing_frequency` (in `SRC-002`), and `refund_amount_usd` (in `SRC-003`) exist. | **Pending** |
| `SRC-007` | **Monthly Subscription History** (`subscription_monthly_history.csv`) | Billing/subscription snapshot export -> `data/raw/` (or derived in `staging`/`marts` via date-spine expansion of `SRC-002`) | Required for point-in-time MRR waterfalls, opening customer base churn, and NRR/GRR cohorts. Can be partially reconstructed in `staging` from `SRC-002` (`start_date`, `end_date`, `mrr_amount`), though mid-subscription seat/plan changes are not separately logged in `SRC-002`. | **Pending (Derivable in Staging with Caveats)** |
| `SRC-008` | **Marketing Campaigns & Spend** (`marketing_campaigns.csv`) | Ad platform / marketing attribution export -> `data/raw/` | Required for **CAC** and **Campaign ROI** (`fact_campaign_daily`). Currently `SRC-001` only includes an account-level `referral_source` (`organic`, `other`, `ads`, `event`, `partner`) with no campaign ID, impression/click volume, or spend data. | **Pending** |
| `SRC-009` | **Sales Opportunities / CRM Pipeline** (`sales_opportunities.csv`) | CRM export (e.g., HubSpot/Salesforce schema) -> `data/raw/` | Required for **Sales Conversion Rate**, **Opportunity Win Rate**, **Average Sales Cycle**, and stage drop-off analysis (`fact_opportunity`). Not present in `SRC-001`–`SRC-005`. | **Pending** |
| `SRC-010` | **Subscription Plan Catalog** (`subscription_plans.csv`) | Pricing/product catalog export -> `data/raw/` | Currently `plan_tier` (`Basic`, `Pro`, `Enterprise`) and unit pricing (`$19`, `$49`, `$199` per seat/month) are embedded directly in `SRC-002`. A dedicated catalog table is pending if discounts, add-ons, or annual discount tiers are introduced. | **Pending (Derivable from SRC-002)** |

---

## 3. Acquisition Notes for Pending Datasets

If external datasets are acquired on Day 2+, they must:
1. Be placed unmodified inside `data/raw/` with their original filenames.
2. Be registered in this file (`SRC-006+`) with source URL, license, download date, and whether the data is real/anonymized or synthetic.
3. Either share a valid relational join key (`account_id` / `channel`) with `SRC-001` or be documented as a standalone analytical module (or mapped via documented, clearly labeled synthetic enrichment inside `data/synthetic/` if approved).
