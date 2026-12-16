# Dataset Inventory — RevOps360

**Inspection Date:** `2026-12-16`  
**Scope:** All CSV files currently present in `data/raw/` (5 files, 33,100 total records).  
**Classification:** All 5 inspected files belong to the **RavenStack Synthetic SaaS Dataset** (MIT License).

> Every statistic below was computed directly from the raw CSV files on `2026-12-16`. No values have been estimated or fabricated.

---

## Summary Overview

| Filename | Rows | Columns | Exact Duplicate Rows | Potential Primary Key | Potential Foreign Keys | Date Coverage |
| :--- | ---: | ---: | ---: | :--- | :--- | :--- |
| `ravenstack_accounts.csv` | 500 | 10 | 0 | `account_id` (500/500 unique) | None (Root entity) | `signup_date`: 2023-01-02 to 2024-12-31 |
| `ravenstack_subscriptions.csv` | 5,000 | 14 | 0 | `subscription_id` (5,000/5,000 unique) | `account_id` -> `accounts.account_id` | `start_date`: 2023-01-09 to 2024-12-31; `end_date`: 2023-04-05 to 2024-12-31 |
| `ravenstack_churn_events.csv` | 600 | 9 | 0 | `churn_event_id` (600/600 unique) | `account_id` -> `accounts.account_id` | `churn_date`: 2023-01-25 to 2024-12-31 |
| `ravenstack_support_tickets.csv` | 2,000 | 9 | 0 | `ticket_id` (2,000/2,000 unique) | `account_id` -> `accounts.account_id` | `submitted_at`: 2023-01-02 to 2024-12-31; `closed_at`: 2023-01-03 03:00 to 2024-12-31 19:00 |
| `ravenstack_feature_usage.csv` | 25,000 | 8 | 0 | **None cleanly** (`usage_id` has 24,979/25,000 unique; composite key also has 3 duplicates) | `subscription_id` -> `subscriptions.subscription_id` | `usage_date`: 2023-01-01 to 2024-12-31 |

---

## 1. `ravenstack_accounts.csv`

- **Entity:** Customers / Accounts (`SRC-001`, Synthetic)
- **Dimensions:** 500 rows × 10 columns
- **Exact Duplicate Rows:** 0
- **Candidate Primary Key:** `account_id` (500 unique, 0 nulls)
- **Candidate Foreign Keys:** None

| # | Column Name | Observed Type | Missing | Unique | Distribution / Value Summary |
|---:|---|---|---:|---:|---|
| 1 | `account_id` | TEXT (`A-xxxxxx`) | 0 | 500 | Sample: `A-2e4581`, `A-43a9e3`, `A-0a282f` |
| 2 | `account_name` | TEXT | 0 | 500 | `Company_0` through `Company_499` |
| 3 | `industry` | TEXT / CAT | 0 | 5 | `DevTools` (113), `FinTech` (112), `Cybersecurity` (100), `HealthTech` (96), `EdTech` (79) |
| 4 | `country` | TEXT / CAT | 0 | 7 | `US` (291), `UK` (58), `IN` (49), `AU` (32), `DE` (25), `CA` (23), 1 other (`FR` / remaining 22) |
| 5 | `signup_date` | DATE (`YYYY-MM-DD`) | 0 | 370 | Min: `2023-01-02`, Max: `2024-12-31` |
| 6 | `referral_source` | TEXT / CAT | 0 | 5 | `organic` (114), `other` (103), `ads` (98), `event` (96), `partner` (89) |
| 7 | `plan_tier` | TEXT / CAT | 0 | 3 | `Pro` (178), `Basic` (168), `Enterprise` (154) |
| 8 | `seats` | INT | 0 | 73 | Min: `1`, P25: `5`, Median: `15`, Mean: `20.56`, P75: `28`, Max: `163`, Std: `21.04`, Neg: `0`, Zero: `0` |
| 9 | `is_trial` | BOOLEAN | 0 | 2 | `False` (403), `True` (97) |
| 10 | `churn_flag` | BOOLEAN | 0 | 2 | `False` (390), `True` (110) |

---

## 2. `ravenstack_subscriptions.csv`

- **Entity:** Subscriptions (`SRC-002`, Synthetic)
- **Dimensions:** 5,000 rows × 14 columns
- **Exact Duplicate Rows:** 0
- **Candidate Primary Key:** `subscription_id` (5,000 unique, 0 nulls)
- **Candidate Foreign Keys:** `account_id` -> `ravenstack_accounts.account_id` (500 distinct `account_id`s, 0 orphans; average 10.0 subscriptions/account, range 2–19)

| # | Column Name | Observed Type | Missing | Unique | Distribution / Value Summary |
|---:|---|---|---:|---:|---|
| 1 | `subscription_id` | TEXT (`S-xxxxxx`) | 0 | 5,000 | Sample: `S-8cec59`, `S-0f6f44`, `S-51c0d1` |
| 2 | `account_id` | TEXT (`A-xxxxxx`) | 0 | 500 | Max 19 subscriptions per account (`A-d4ac0e`, `A-5a92e7`, `A-592832`, `A-726cfa`) |
| 3 | `start_date` | DATE (`YYYY-MM-DD`) | 0 | 625 | Min: `2023-01-09`, Max: `2024-12-31` |
| 4 | `end_date` | DATE (`YYYY-MM-DD`) | 4,514 | 208 | Null for all 4,514 `churn_flag=False` rows; Min: `2023-04-05`, Max: `2024-12-31` |
| 5 | `plan_tier` | TEXT / CAT | 0 | 3 | `Enterprise` (1,723), `Pro` (1,675), `Basic` (1,602) |
| 6 | `seats` | INT | 0 | 123 | Min: `1`, P25: `14`, Median: `24`, Mean: `29.85`, P75: `40`, Max: `189`, Std: `23.09`, Neg: `0`, Zero: `0` |
| 7 | `mrr_amount` | INT | 0 | 306 | Min: `0`, P25: `285`, Median: `931`, Mean: `2,267.75`, P75: `2,786`, Max: `33,830`, Std: `3,421.38`, Neg: `0`, Zero: `778` (all trials) |
| 8 | `arr_amount` | INT | 0 | 306 | Min: `0`, P25: `3,420`, Median: `11,172`, Mean: `27,212.99`, P75: `33,432`, Max: `405,960`, Std: `41,056.50`, Neg: `0`, Zero: `778` (`arr = mrr * 12` for 100% of rows) |
| 9 | `is_trial` | BOOLEAN | 0 | 2 | `False` (4,222), `True` (778) |
| 10 | `upgrade_flag` | BOOLEAN | 0 | 2 | `False` (4,471), `True` (529) |
| 11 | `downgrade_flag` | BOOLEAN | 0 | 2 | `False` (4,782), `True` (218) |
| 12 | `churn_flag` | BOOLEAN | 0 | 2 | `False` (4,514), `True` (486) |
| 13 | `billing_frequency` | TEXT / CAT | 0 | 2 | `monthly` (2,539), `annual` (2,461) |
| 14 | `auto_renew_flag` | BOOLEAN | 0 | 2 | `True` (4,005), `False` (995) |

---

## 3. `ravenstack_churn_events.csv`

- **Entity:** Customer Churn & Cancellation Events (`SRC-003`, Synthetic)
- **Dimensions:** 600 rows × 9 columns
- **Exact Duplicate Rows:** 0
- **Candidate Primary Key:** `churn_event_id` (600 unique, 0 nulls)
- **Candidate Foreign Keys:** `account_id` -> `ravenstack_accounts.account_id` (352 distinct `account_id`s, 0 orphans; up to 5 events per account). Note: **No `subscription_id` foreign key exists in this file.**

| # | Column Name | Observed Type | Missing | Unique | Distribution / Value Summary |
|---:|---|---|---:|---:|---|
| 1 | `churn_event_id` | TEXT (`C-xxxxxx`) | 0 | 600 | Sample: `C-816288`, `C-5a81e7`, `C-a174be` |
| 2 | `account_id` | TEXT (`A-xxxxxx`) | 0 | 352 | Multiple events per account (e.g., `A-0a62f5`: 5, `A-180abf`: 5) |
| 3 | `churn_date` | DATE (`YYYY-MM-DD`) | 0 | 311 | Min: `2023-01-25`, Max: `2024-12-31` |
| 4 | `reason_code` | TEXT / CAT | 0 | 6 | `features` (114), `support` (104), `budget` (104), `unknown` (95), `competitor` (92), `pricing` (91) |
| 5 | `refund_amount_usd` | FLOAT | 0 | 142 | Min: `0.0`, P25: `0.0`, Median: `0.0`, Mean: `14.42`, P75: `0.0`, Max: `392.92`, Std: `39.22`, Neg: `0`, Zero: `458` |
| 6 | `preceding_upgrade_flag` | BOOLEAN | 0 | 2 | `False` (477), `True` (123) |
| 7 | `preceding_downgrade_flag` | BOOLEAN | 0 | 2 | `False` (547), `True` (53) |
| 8 | `is_reactivation` | BOOLEAN | 0 | 2 | `False` (539), `True` (61) |
| 9 | `feedback_text` | TEXT / CAT | 148 | 3 | `too expensive` (161), `missing features` (155), `switched to competitor` (136); 24.7% missing |

---

## 4. `ravenstack_support_tickets.csv`

- **Entity:** Customer Support Tickets (`SRC-004`, Synthetic)
- **Dimensions:** 2,000 rows × 9 columns
- **Exact Duplicate Rows:** 0
- **Candidate Primary Key:** `ticket_id` (2,000 unique, 0 nulls)
- **Candidate Foreign Keys:** `account_id` -> `ravenstack_accounts.account_id` (492 distinct `account_id`s, 0 orphans; max 11 tickets for `A-bb3bd4`)

| # | Column Name | Observed Type | Missing | Unique | Distribution / Value Summary |
|---:|---|---|---:|---:|---|
| 1 | `ticket_id` | TEXT (`T-xxxxxx`) | 0 | 2,000 | Sample: `T-0024de`, `T-4d04b9`, `T-d5e12f` |
| 2 | `account_id` | TEXT (`A-xxxxxx`) | 0 | 492 | 8 of 500 accounts have 0 support tickets |
| 3 | `submitted_at` | DATE (`YYYY-MM-DD`) | 0 | 671 | Min: `2023-01-02`, Max: `2024-12-31` |
| 4 | `closed_at` | DATETIME (`YYYY-MM-DD HH:MM:SS`) | 0 | 1,893 | Min: `2023-01-03 03:00:00`, Max: `2024-12-31 19:00:00` |
| 5 | `resolution_time_hours` | INT | 0 | 72 | Min: `1`, P25: `17`, Median: `35`, Mean: `35.86`, P75: `54`, Max: `72`, Std: `21.14`, Neg: `0`, Zero: `0` |
| 6 | `priority` | TEXT / CAT | 0 | 4 | `urgent` (514), `high` (510), `medium` (491), `low` (485) |
| 7 | `first_response_time_minutes` | INT | 0 | 180 | Min: `1`, P25: `43`, Median: `88`, Mean: `88.48`, P75: `131`, Max: `180`, Std: `51.53`, Neg: `0`, Zero: `0` |
| 8 | `satisfaction_score` | INT | 825 | 3 | Values only in `{3, 4, 5}`; Min: `3`, P25: `3`, Median: `4`, Mean: `3.98`, P75: `5`, Max: `5`, Std: `0.81`; 41.25% missing |
| 9 | `escalation_flag` | BOOLEAN | 0 | 2 | `False` (1,905), `True` (95) |

---

## 5. `ravenstack_feature_usage.csv`

- **Entity:** Product Feature Usage Telemetry (`SRC-005`, Synthetic)
- **Dimensions:** 25,000 rows × 8 columns
- **Exact Duplicate Rows:** 0
- **Candidate Primary Key:** **None valid in raw** — `usage_id` has **21 duplicate IDs** (24,979 unique out of 25,000 rows), and `(subscription_id, usage_date, feature_name)` has **3 duplicates**. A surrogate/row-number key is required in staging.
- **Candidate Foreign Keys:** `subscription_id` -> `ravenstack_subscriptions.subscription_id` (4,967 distinct `subscription_id`s, 0 orphans; 33 subscriptions have no recorded usage)

| # | Column Name | Observed Type | Missing | Unique | Distribution / Value Summary |
|---:|---|---|---:|---:|---|
| 1 | `usage_id` | TEXT (`U-xxxxxx`) | 0 | 24,979 | **21 duplicate IDs** representing distinct events (ID hash collisions) |
| 2 | `subscription_id` | TEXT (`S-xxxxxx`) | 0 | 4,967 | Max 16 usage rows per subscription (`S-0896f4`) |
| 3 | `usage_date` | DATE (`YYYY-MM-DD`) | 0 | 731 | Min: `2023-01-01`, Max: `2024-12-31` |
| 4 | `feature_name` | TEXT / CAT | 0 | 40 | `feature_1` through `feature_40` (approx. 600–659 rows each) |
| 5 | `usage_count` | INT | 0 | 27 | Min: `0`, P25: `8`, Median: `10`, Mean: `10.02`, P75: `12`, Max: `26`, Std: `3.14`, Neg: `0`, Zero: `2` |
| 6 | `usage_duration_secs` | INT | 0 | 4,168 | Min: `0`, P25: `1,350`, Median: `2,760`, Mean: `3,042.20`, P75: `4,400`, Max: `12,696`, Std: `2,056.54`, Neg: `0`, Zero: `2` |
| 7 | `error_count` | INT | 0 | 9 | Min: `0`, P25: `0`, Median: `0`, Mean: `0.56`, P75: `1`, Max: `8`, Std: `1.01`, Neg: `0`, Zero: `17,269` |
| 8 | `is_beta_feature` | BOOLEAN | 0 | 2 | `False` (22,456), `True` (2,544) |

---

## 6. Pending Entities (Not Present in Current Raw Files)

The following required analytical entities have **0 raw files** currently in `data/raw/`:
- **Invoices** (`invoices.csv`) — Pending (`SRC-006`)
- **Monthly Subscription History** (`subscription_monthly_history.csv`) — Pending (`SRC-007`)
- **Marketing Campaigns** (`marketing_campaigns.csv`) — Pending (`SRC-008`)
- **Sales Opportunities** (`sales_opportunities.csv`) — Pending (`SRC-009`)
