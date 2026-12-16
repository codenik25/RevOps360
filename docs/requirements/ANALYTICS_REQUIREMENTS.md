# Analytics Requirements — RevOps360

**Document Version:** 1.0 (Day 1 Baseline)  
**Date:** 2026-12-16  
**Scope:** 22 governed business and analytical questions across Revenue, Customer, Sales, Marketing, Operations/Support, and Forecasting, aligned with [BRD.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/business-analysis/BRD.md), [KPI_DICTIONARY.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/business-analysis/KPI_DICTIONARY.md), and [database_design.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/database/schema/database_design.md).

> **Readiness Tagging:** Questions marked **Available (Day 1)** can be executed once `SRC-001`–`SRC-005` are loaded into PostgreSQL. Questions marked **Pending** depend on supplementary datasets (`SRC-006`, `SRC-008`, `SRC-009`).

---

## 1. Revenue Analytics (`AR-001` to `AR-005`)

### `AR-001`: Which subscription plans generate the most revenue?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.fact_subscription_monthly` (`mrr_amount_usd`, `arr_amount_usd`, `seats`, `is_trial`, `is_active_at_month_end`), `marts.dim_plan` (`plan_tier`, `billing_frequency`), `marts.dim_date`
- **Required SQL Analysis:** Filter `is_trial = FALSE AND is_active_at_month_end = TRUE` at the latest snapshot month (and cumulative historical period); `GROUP BY plan_tier, billing_frequency`; `SUM(mrr_amount_usd)`, `SUM(arr_amount_usd)`, `COUNT(DISTINCT subscription_id)`, and compute `% share of total MRR` via `SUM() OVER ()`.
- **Required KPI:** `KPI-001` (MRR), `KPI-002` (ARR)
- **Recommended Visualization:** Stacked Bar Chart + Donut/Treemap (MRR by `plan_tier` split by `billing_frequency`)
- **Business Decision Supported:** Pricing packaging optimization, annual-billing incentive design, and sales quota weighting across Basic/Pro/Enterprise tiers.

### `AR-002`: What is the monthly recurring revenue trend?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.fact_subscription_monthly`, `marts.dim_date` (`year_month`, `month_end_date`)
- **Required SQL Analysis:** Aggregate `SUM(mrr_amount_usd)` and `SUM(arr_amount_usd)` by `year_month` (`2023-01` to `2024-12`), decomposed into New, Expansion, Contraction, and Churned MRR via `marts.vw_account_monthly_mrr` (`LAG(account_mrr)` window function).
- **Required KPI:** `KPI-001` (MRR), `KPI-002` (ARR), `KPI-015` (Expansion MRR)
- **Recommended Visualization:** MRR Waterfall Chart (monthly movements) + Dual-Axis Line/Area Chart (MRR trend)
- **Business Decision Supported:** Executive revenue pacing, board reporting, and identifying inflection points in net recurring growth.

### `AR-003`: What is the month-over-month growth rate?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.vw_executive_kpi_monthly` (derived from `fact_subscription_monthly` + `dim_date`)
- **Required SQL Analysis:** Compute `(mrr_t - LAG(mrr_t) OVER (ORDER BY year_month)) / NULLIF(LAG(mrr_t) OVER (ORDER BY year_month), 0) * 100` alongside 3-month rolling average growth.
- **Required KPI:** `KPI-003` (Revenue Growth Rate)
- **Recommended Visualization:** Combo Bar & Line Chart (Monthly Net New MRR bars + MoM Growth % line)
- **Business Decision Supported:** Detecting growth acceleration/deceleration early and adjusting GTM spend or hiring plans.

### `AR-004`: Where is revenue declining?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.fact_subscription_monthly`, `marts.dim_customer` (`industry`, `country`), `marts.dim_plan` (`plan_tier`), `marts.fact_churn_event` (`reason_code`, `refund_amount_usd`)
- **Required SQL Analysis:** Compute Contraction MRR + Churned MRR grouped by `industry`, `country`, `plan_tier`, and `year_month`; rank segments by negative net MRR delta and join `fact_churn_event` to summarize top `reason_code` drivers (`budget`, `pricing`, `features`, `competitor`, `support`).
- **Required KPI:** `KPI-009` (NRR), `KPI-010` (GRR), `KPI-001` (MRR delta)
- **Recommended Visualization:** Heatmap (Industry × Plan Tier Net MRR Loss) + Pareto Bar Chart of Churn Reasons
- **Business Decision Supported:** Pinpointing leaking segments for targeted product roadmap fixes, pricing adjustments, or regional CS interventions.

### `AR-005`: How does billed/invoiced cash revenue compare to recognized MRR?
- **Readiness:** **Pending** (`SRC-006` Invoices required; partial refund data available in `SRC-003`)
- **Required Data:** `marts.fact_invoice` (`invoice_amount_usd`, `invoice_status`), `marts.fact_subscription_monthly` (`mrr_amount_usd`), `marts.fact_churn_event` (`refund_amount_usd`), `marts.dim_date`
- **Required SQL Analysis:** Aggregate monthly `SUM(invoice_amount_usd)` where `invoice_status = 'paid'` minus `SUM(refund_amount_usd)`, joined on `year_month` against `SUM(mrr_amount_usd)` to quantify cash vs. recurring timing variance (e.g., annual upfront renewals).
- **Required KPI:** `KPI-016` (Invoiced Revenue), `KPI-001` (MRR)
- **Recommended Visualization:** Grouped Column & Variance Line Chart (Invoiced Cash vs. Normalized MRR)
- **Business Decision Supported:** CFO working-capital planning, deferred revenue reconciliation, and annual prepay cash incentives.

---

## 2. Customer & Retention Analytics (`AR-006` to `AR-010`)

### `AR-006`: Which customer segments have the highest lifetime value?
- **Readiness:** Available (Day 1 for Gross Revenue CLV; Gross Margin % `TBD`)
- **Required Data:** `marts.fact_subscription_monthly`, `marts.dim_customer` (`industry`, `country`), `marts.dim_plan` (`plan_tier`), `marts.dim_channel` (`channel_code`)
- **Required SQL Analysis:** Group by `industry`, `country`, `plan_tier`, and `channel_code`; calculate segment `ARPC = SUM(mrr) / COUNT(DISTINCT active_paying_customers)` and rolling monthly logo churn rate; compute `CLV = ARPC / NULLIF(monthly_logo_churn_rate, 0)`.
- **Required KPI:** `KPI-007` (CLV), `KPI-008` (ARPC), `KPI-004` (Customer Churn Rate)
- **Recommended Visualization:** Scatter/Bubble Plot (ARPC vs. Monthly Retention Rate by Segment, sized by Active Accounts)
- **Business Decision Supported:** Ideal Customer Profile (ICP) refinement and prioritizing high-CLV verticals/geographies in sales & marketing budgets.

### `AR-007`: Which customer groups have the highest churn?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.vw_account_monthly_mrr`, `marts.dim_customer` (`industry`, `country`, `account_seats`), `marts.dim_plan` (`plan_tier`, `billing_frequency`), `marts.dim_channel`
- **Required SQL Analysis:** Evaluate opening paying accounts at $t-1$ that drop to `0` active paying MRR at $t$, grouped by `plan_tier`, `billing_frequency`, `industry`, `country`, and `channel_code`. Report both Opening Logo Churn % and Subscription Churn % (`DQ-003`).
- **Required KPI:** `KPI-004` (Customer Churn Rate), `KPI-010` (GRR)
- **Recommended Visualization:** Horizontal Sorted Bar Chart (Churn Rate % by Segment with 95% Wilson CI or Account Count labels)
- **Business Decision Supported:** Identifying high-risk customer cohorts for onboarding redesign, contract lock-in incentives (monthly -> annual), or CSM coverage reallocation.

### `AR-008`: What are the customer retention patterns?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.vw_account_monthly_mrr`, `marts.dim_customer`, `marts.dim_date`
- **Required SQL Analysis:** Compare monthly logo retention (`KPI-005`), GRR (`KPI-010`), and NRR (`KPI-009`) over time and across tenure buckets (`0–3m`, `4–6m`, `7–12m`, `12m+`), plus reactivation frequency (`fact_churn_event.is_reactivation = TRUE`).
- **Required KPI:** `KPI-005` (Customer Retention Rate), `KPI-009` (NRR), `KPI-010` (GRR)
- **Recommended Visualization:** Multi-Line Retention Trend + Tenure Hazard Curve
- **Business Decision Supported:** Pinpointing the exact lifecycle month where drop-off spikes (e.g., month 1–3 onboarding cliff vs. month 12 annual renewal).

### `AR-009`: Which customer cohorts retain the longest?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.dim_customer` (`signup_month_key`), `marts.vw_account_monthly_mrr` (`snapshot_month_key`, `account_mrr_usd`), `marts.dim_plan`
- **Required SQL Analysis:** Compute `cohort_month = signup_month_key`, `months_since_signup = (year_month_diff)`, and calculate `% of Cohort Retained` and `% of Cohort Initial MRR Retained (Cohort NRR)` at $M+0, M+1, \dots, M+23$.
- **Required KPI:** `KPI-005` (Customer Retention Rate), `KPI-009` (NRR)
- **Recommended Visualization:** Triangle Cohort Retention Matrix Heatmap (Rows = Signup Month, Columns = Months Since Signup)
- **Business Decision Supported:** Measuring whether product/onboarding improvements in newer 2024 cohorts outperform 2023 cohorts.

### `AR-010`: What is the Net and Gross Revenue Retention across plan tiers and channels?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.fact_subscription_monthly`, `marts.dim_plan`, `marts.dim_channel`
- **Required SQL Analysis:** Partition `vw_account_monthly_mrr` by primary `plan_tier` and `channel_code` to compute `NRR` and `GRR` per segment alongside `Expansion MRR`.
- **Required KPI:** `KPI-009` (NRR), `KPI-010` (GRR), `KPI-015` (Expansion MRR)
- **Recommended Visualization:** Dumbbell / Bullet Chart (comparing GRR vs. NRR against the 100% benchmark per tier/channel)
- **Business Decision Supported:** Evaluating which channels bring "land-and-expand" customers vs. leaky low-expansion logos.

---

## 3. Sales Pipeline Analytics (`AR-011` to `AR-014`)

### `AR-011`: Which sales stages have the highest drop-off?
- **Readiness:** **Pending** (`SRC-009` Sales Opportunities required)
- **Required Data:** `marts.fact_opportunity` (`opportunity_id`, `stage_name`, `is_closed`, `is_won`, `expected_arr_usd`)
- **Required SQL Analysis:** Aggregate deal count and pipeline ARR by ordered `stage_name`; compute stage-to-stage progression rate and `Closed Lost` concentration per stage.
- **Required KPI:** `KPI-012` (Sales Conversion Rate), `KPI-013` (Opportunity Win Rate)
- **Recommended Visualization:** Sales Funnel Chart with Stage Conversion & Drop-Off % annotations
- **Business Decision Supported:** Sales enablement coaching, stage-gate qualification enforcement, and deal-desk pricing support at bottleneck stages.

### `AR-012`: Which channels generate the highest conversion rate?
- **Readiness:** **Pending** for full CRM pipeline (`SRC-009`); **Partial Trial-to-Paid Proxy Available (Day 1)** via `SRC-001` + `SRC-002`
- **Required Data:** Full: `marts.fact_opportunity` + `marts.dim_channel`; Proxy: `marts.dim_customer` (`channel_sk`, `initial_is_trial`) + `marts.fact_subscription_monthly` (`is_trial = FALSE`)
- **Required SQL Analysis:** Full: `COUNT(won) / COUNT(total qualified opps)` by `channel_code`; Day 1 Proxy: `% of accounts starting on trial that later hold >= 1 paid subscription` grouped by `channel_code`.
- **Required KPI:** `KPI-012` (Sales Conversion Rate)
- **Recommended Visualization:** Ranked Horizontal Bar Chart (Conversion Rate % by Channel with Sample Volume)
- **Business Decision Supported:** Shifting SDR/sales follow-up capacity and lead routing toward highest-converting acquisition channels.

### `AR-013`: What is the average sales cycle?
- **Readiness:** **Pending** (`SRC-009` Sales Opportunities required)
- **Required Data:** `marts.fact_opportunity` (`created_date_key`, `close_date_key`, `sales_cycle_days`, `is_won`), `marts.dim_plan`, `marts.dim_channel`
- **Required SQL Analysis:** Filter `is_won = TRUE`; compute `AVG(sales_cycle_days)`, `PERCENTILE_CONT(0.5)` (median), and `P90` grouped by `proposed_plan_sk` and `channel_sk`.
- **Required KPI:** `KPI-014` (Average Sales Cycle)
- **Recommended Visualization:** Box Plot / Bar Chart of Mean & Median Days to Close by Plan Tier
- **Business Decision Supported:** Quarterly revenue attainment forecasting and sales rep pipeline coverage multipliers.

### `AR-014`: What is the opportunity win rate by plan tier and deal size?
- **Readiness:** **Pending** (`SRC-009` Sales Opportunities required)
- **Required Data:** `marts.fact_opportunity` (`is_closed`, `is_won`, `expected_arr_usd`), `marts.dim_plan`, `marts.dim_date`
- **Required SQL Analysis:** Filter `is_closed = TRUE`; compute `SUM(CASE WHEN is_won THEN 1 ELSE 0 END)::NUMERIC / COUNT(*) * 100` by `plan_tier`, deal-size band, and `year_quarter`.
- **Required KPI:** `KPI-013` (Opportunity Win Rate)
- **Recommended Visualization:** Trend Line + Matrix Table (Win Rate % by Quarter & Plan Tier)
- **Business Decision Supported:** Competitive win/loss review and discounting guardrails for mid-market vs. enterprise deals.

---

## 4. Marketing Effectiveness Analytics (`AR-015` to `AR-017`)

### `AR-015`: Which campaigns generate the highest ROI?
- **Readiness:** **Pending** (`SRC-008` Marketing Campaigns required)
- **Required Data:** `marts.fact_campaign_daily` (`campaign_id`, `campaign_name`, `spend_usd`), `marts.fact_subscription_monthly` (attributed New ARR), `marts.dim_channel`
- **Required SQL Analysis:** Join campaign spend totals to attributed customer first-year ARR (`SUM(arr_amount_usd)`); compute `(attributed_arr - spend) / NULLIF(spend, 0) * 100` per campaign.
- **Required KPI:** `KPI-011` (Campaign ROI)
- **Recommended Visualization:** Quadrant Scatter Plot (Campaign Spend vs. Campaign ROI %, colored by Channel)
- **Business Decision Supported:** Reallocating marketing budget from negative-ROI campaigns to high-return programs.

### `AR-016`: What is the customer acquisition cost by channel?
- **Readiness:** **Pending** (`SRC-008` Marketing Campaigns required; new paying customer denominator available from `SRC-001`+`SRC-002`)
- **Required Data:** `marts.fact_campaign_daily` (`spend_usd`), `marts.dim_channel`, `marts.fact_subscription_monthly` (first paid month per `customer_sk`)
- **Required SQL Analysis:** Aggregate `SUM(spend_usd)` by `channel_code` and `year_month` divided by `COUNT(DISTINCT new_paying_customer_sk)` acquired from that channel; pair with `KPI-007` to compute `CLV:CAC` ratio.
- **Required KPI:** `KPI-006` (CAC), `KPI-007` (CLV)
- **Recommended Visualization:** Grouped Bar Chart (CAC vs. CLV/3 threshold by Channel)
- **Business Decision Supported:** Channel unit-economics validation and CAC payback period control.

### `AR-017`: Which acquisition channels drive the highest new MRR and customer quality?
- **Readiness:** Available (Day 1 — volume & quality only; spend/CAC pending `SRC-008`)
- **Required Data:** `marts.dim_customer`, `marts.dim_channel`, `marts.fact_subscription_monthly`
- **Required SQL Analysis:** Group by `channel_code`; measure total paying customers acquired, initial ARPC, 6-month retention rate, and cumulative active MRR contribution.
- **Required KPI:** `KPI-001` (MRR), `KPI-008` (ARPC), `KPI-005` (Customer Retention Rate)
- **Recommended Visualization:** Multi-Metric Channel Scorecard Bar Chart
- **Business Decision Supported:** Identifying which organic/partner/event channels produce durable, high-ARPC accounts even before full spend attribution arrives.

---

## 5. Operations & Customer Support Analytics (`AR-018` to `AR-020`)

### `AR-018`: Does support ticket frequency correlate with churn?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.fact_support_ticket` (`customer_sk`, `ticket_id`, `priority`, `escalation_flag`, `resolution_time_hours`, `satisfaction_score`), `marts.fact_subscription_monthly` (`churned_in_month_flag`), `marts.fact_churn_event`
- **Required SQL Analysis:** Aggregate per-account and rolling 30/90-day ticket counts, urgent/high ticket share, escalation rate, and mean resolution time; compare distributions (and compute Pearson/Spearman correlation or logistic odds) across churned vs. retained accounts.
- **Required KPI:** `KPI-004` (Customer Churn Rate) + Support Operational Metrics (Ticket Frequency, Escalation Rate)
- **Recommended Visualization:** Box/Violin Plot + Churn Rate Bar Chart by Ticket Volume Bucket (`0–2`, `3–5`, `6+` tickets)
- **Business Decision Supported:** Setting automated Customer Success health-score alert thresholds when ticket volume or escalations spike.

### `AR-019`: Which customer groups generate the most support requests?
- **Readiness:** Available (Day 1)
- **Required Data:** `marts.fact_support_ticket`, `marts.dim_customer` (`industry`, `country`), `marts.fact_subscription_monthly` + `marts.dim_plan` (`plan_tier`)
- **Required SQL Analysis:** Join tickets to `dim_customer` and active `plan_tier`; compute total tickets, tickets per active account, escalation %, average `first_response_time_minutes`, average `resolution_time_hours`, and non-null CSAT (`DQ-005`) by `industry`, `country`, and `plan_tier`.
- **Required KPI:** Support Ticket Volume per Account, Escalation Rate, Mean CSAT (with `58.75%` coverage tag)
- **Recommended Visualization:** Stacked Bar Chart (Tickets by Priority across Industry/Plan Tier) + SLA KPI Cards
- **Business Decision Supported:** Support staffing by region/tier and targeted documentation or product UX fixes for high-ticket segments.

### `AR-020`: How do product feature adoption and error counts relate to customer retention?
- **Readiness:** Available (Day 1 — with `DQ-002` sensitivity handling)
- **Required Data:** `marts.fact_feature_usage_daily` (`customer_sk`, `feature_name`, `usage_count`, `usage_duration_secs`, `error_count`, `is_beta_feature`, `is_within_sub_window`), `marts.fact_subscription_monthly`
- **Required SQL Analysis:** Aggregate distinct features adopted, total usage duration, beta adoption flag, and error rate (`SUM(error_count)/NULLIF(SUM(usage_count),0)`) per account/subscription; run sensitivity check with and without `is_within_sub_window = TRUE` (`DQ-002`), comparing retained vs. churned cohorts.
- **Required KPI:** `KPI-005` (Customer Retention Rate), `KPI-004` (Customer Churn Rate)
- **Recommended Visualization:** Feature Adoption vs. Error Rate Scatter + Top Sticky Features Bar Chart
- **Business Decision Supported:** Product-led retention playbooks (driving adoption of sticky features and prioritizing high-error modules).

---

## 6. Predictive & Forecasting Analytics (`AR-021` to `AR-022`)

### `AR-021`: What is the expected revenue for the next three months?
- **Readiness:** Available (Day 1 — historical 24-month MRR series `2023-01` to `2024-12`)
- **Required Data:** `marts.vw_executive_kpi_monthly` (`year_month`, `mrr_usd`, `new_mrr_usd`, `expansion_mrr_usd`, `contraction_mrr_usd`, `churned_mrr_usd`), `marts.dim_plan`
- **Required SQL Analysis:** Extract clean monthly MRR time series from `marts.vw_executive_kpi_monthly` (total and by `plan_tier`); feed into Python forecasting models (ETS / Prophet / ARIMA / cohort-driver baseline) to project $t+1, t+2, t+3$ MRR with 80%/95% prediction intervals.
- **Required KPI:** `KPI-001` (MRR), `KPI-002` (ARR), `KPI-003` (Revenue Growth Rate)
- **Recommended Visualization:** Time-Series Forecast Line Chart with Shaded Confidence Bands (Actuals 2023–2024 + 3-Month Forecast)
- **Business Decision Supported:** Quarterly financial budgeting, hiring/burn pacing, and revenue variance alerts for CEO & CFO.

### `AR-022`: Which customer segments have the highest churn risk?
- **Readiness:** Available (Day 1 — account/subscription behavioral & support features)
- **Required Data:** `marts.vw_customer_health_360` (combining `dim_customer`, `fact_subscription_monthly`, `fact_support_ticket`, `fact_feature_usage_daily`, `fact_churn_event`)
- **Required SQL Analysis:** Build leak-free feature matrix per account/subscription (seats, plan tier, billing frequency, auto-renew flag, tenure, ticket count, urgent/escalation ratio, error rate, usage intensity); train Python classification models (Logistic Regression, Random Forest / XGBoost) to score probability of churn and aggregate risk scores by `industry`, `plan_tier`, `country`, and `channel_code`.
- **Required KPI:** `KPI-004` (Customer Churn Rate), Revenue-at-Risk (Active MRR × Predicted Churn Probability)
- **Recommended Visualization:** Risk Matrix Heatmap (Churn Risk Band × MRR Tier) + Account Risk Watchlist Table with Top SHAP Drivers
- **Business Decision Supported:** Prioritizing CSM outreach toward high-MRR, high-churn-probability accounts before renewal dates.
