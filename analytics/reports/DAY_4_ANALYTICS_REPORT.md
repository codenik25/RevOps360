# Day 4 Exploratory Analytics, Forecasting & Churn Risk Report — RevOps360

**Report Date:** `2026-12-17`  
**Data Classification:** Public **Synthetic** SaaS Dataset (RavenStack, MIT License, `2023-01-01`–`2024-12-31`)  
**Status:** **Completed & Verified** (`29 / 29` Pytest tests passing across Day 2, Day 3, and Day 4)

---

## 1. Pre-Analysis Validation Findings

Before running forecasting or risk scoring, all 19 SQL views in `marts` and the 24-month MRR waterfall were audited against underlying `staging.stg_subscriptions`:

1. **Exact Mathematical Reconciliation (`0.00` USD Discrepancy):**
   - Across all `24` months (`2023-01`–`2024-12`), `new_mrr + expansion_mrr + reactivated_mrr - contraction_mrr - account_churned_mrr == net_new_mrr` holds with `0.00` USD max difference.
   - `2024-12` ending MRR (`$10,159,608.00`, ARR `$121,915,296.00`, `+20.08%` MoM growth) reconciles 1:1 to `3,814` open paid subscriptions across `500` active paying accounts.
2. **Root Cause of `$10,159,608` MRR & `+20.08%` MoM Growth (Synthetic Distortion):**
   - **Multi-Subscription Accumulation:** Accounts average `8.44` total paid subscriptions (`1`–`17` per account) and `7.63` open paid subscriptions (`1`–`16` per account) at `2024-12`.
   - **Right-Boundary Start Surge:** Because `start_date` was sampled uniformly between `account.signup_date` and `2024-12-31`, new paid subscription starts accelerate sharply in late 2024: `2024-09` (`363`), `2024-10` (`424`), `2024-11` (`527`), and `2024-12` (`807` new paid subscriptions adding `$2,273,427.00` gross started MRR, of which `88` also ended in `2024-12`).
   - **Concurrent Expansion Effect:** Adding new concurrent subscriptions to already-paying accounts inflates account-level `expansion_mrr_usd` (`$1,365,101.00` in `2024-12`) even without seat/tier upgrades on existing contracts.
3. **Churn Label Reassessment (`DQ-003`):**
   - Account-level permanent churn at `2024-12` is `0 / 500` (only `2` temporary mid-period drops occurred in `2023-11` and `2024-09`, both reactivating).
   - Subscription-level churn totals `408 / 4,222` paid subscriptions (`9.66%`), while raw `accounts.churn_flag` (`110`), `subscriptions.churn_flag` (`312` accounts), and `churn_events` (`352` accounts) conflict across `400 / 500` (`80.0%`) accounts.

---

## 2. Exploratory Data Analysis Deliverables

- **Executed Notebook:** [01_revops360_eda.ipynb](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/notebooks/01_revops360_eda.ipynb)
- **Reproducible Script & JSON Summary:** [eda_validation.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/scripts/eda_validation.py) and [eda_validation_summary.json](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/reports/eda_validation_summary.json)
- **Interactive Altair Charts (`analytics/reports/figures/`):**
  - `eda_mrr_trend.html`, `eda_mrr_movements.html`, `eda_revenue_by_plan.html`, `eda_revenue_by_region.html`, `eda_cohort_nrr_heatmap.html`, `eda_paid_sub_starts_surge.html`

### Key EDA Statistical Highlights
- **Account MRR Skewness (`2024-12`):** Mean `$20,319.22`, Median `$16,654.00`, P90 `$37,959.80` across `500` accounts.
- **Plan & Regional Mix (`2024-12`):** Enterprise (`$7,546,876.00`, `74.28%`), Pro (`18.95%`), Basic (`6.77%`); US accounts for `58.95%` (`$5,988,874.00`) of MRR.
- **Support & Usage Anomalies:** `825 / 2,000` (`41.25%`) missing CSAT (`3–5` scale only); `1,077 / 2,000` (`53.85%`) tickets submitted before `signup_date`; `19,432 / 25,000` (`77.73%`) usage events outside subscription windows (`DQ-002`); `42` rows involved in `21` `usage_id` collisions (`DQ-001`); `23` simultaneous upgrade+downgrade rows (`DQ-004`).

---

## 3. Three-Month MRR Forecasting Summary (Exploratory / Synthetic)

Full methodology and backtest tables: [FORECASTING_METHODOLOGY.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/FORECASTING_METHODOLOGY.md).
- **Selected Model (4-Fold Expanding 3M Backtest):** `Holt_Linear_ES` (`alpha = 0.99`, `beta = 0.99`) achieved `Mean MAE = $386,752.40`, `Mean RMSE = $460,042.55`, `Mean MAPE = 6.96%` (`0.299x` `Naive_Baseline` RMSE of `$1,540,838.87`).
- **Exploratory 3-Month Projection (Synthetic Data Only, $N=24$):**
  - `2025-01`: `$11,851,100.14` (`95% PI`: `$11,213,513.70` – `$12,488,686.59`)
  - `2025-02`: `$13,546,034.69` (`95% PI`: `$12,644,351.29` – `$14,447,718.09`)
  - `2025-03`: `$15,240,969.24` (`95% PI`: `$14,136,637.12` – `$16,345,301.35`)
- **Limitation:** Based on `24` synthetic months shaped by late-2024 subscription-start accumulation; **not** business-grade real-world accuracy.

---

## 4. Churn Risk Validation Gate & Heuristic Triage Score

Full validation audit: [CHURN_MODEL_VALIDATION.md](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/docs/reports/CHURN_MODEL_VALIDATION.md).
- **Gate Decision:** **`REJECT_SUPERVISED_CLASSIFIER`** — supervised modeling is blocked due to `0` permanent account churns at `2024-12`, `80.0%` cross-source churn-flag conflict (`DQ-003`), `53.85%` pre-signup tickets, `77.73%` out-of-window usage (`DQ-002`), and missing `subscription_id` on tickets and churn events.
- **Fallback Implemented:** Explainable **Heuristic Customer Risk Index (`0–100`)** in [churn_risk_scorer.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/models/churn_risk_scorer.py) (`is_calibrated_probability = False`), scoring all `500` accounts (`High >= 42`: `34` accounts / `$511,184.00` MRR exposure; `Medium 30–41.9`: `188` accounts; `Low < 30`: `278` accounts).

---

## 5. Reproducible Execution & Verification Commands

```powershell
# 1. Pre-analysis validation & EDA charts
python analytics/scripts/eda_validation.py

# 2. Execute EDA notebook
python -m nbconvert --to notebook --execute --inplace analytics/notebooks/01_revops360_eda.ipynb

# 3. 3-month MRR forecasting & chronological backtests
python analytics/forecasting/mrr_forecast.py

# 4. Churn validation gate & heuristic customer risk scores
python analytics/models/churn_risk_scorer.py

# 5. Run complete Day 2 + Day 3 + Day 4 verification suite
pytest -v
```

**Test Result (`pytest -v`):** **`29 passed in 25.79s`** (`0` failed, `0` skipped).
