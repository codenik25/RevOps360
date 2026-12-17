# Forecasting Methodology & Evaluation — RevOps360

**Document Date:** `2026-12-17`  
**Implementation:** [mrr_forecast.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/forecasting/mrr_forecast.py)  
**Outputs:** [forecast_results.json](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/forecasting/forecast_results.json), [backtest_metrics.csv](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/forecasting/backtest_metrics.csv), [three_month_mrr_forecast.csv](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/forecasting/three_month_mrr_forecast.csv), `analytics/reports/figures/mrr_3month_forecast.html`

---

> **SYNTHETIC DATA & SAMPLE-SIZE DISCLAIMER:** This forecasting pipeline operates on **24 monthly observations** (`2023-01`–`2024-12`) from the **synthetic** RavenStack dataset. Results demonstrate chronological backtesting engineering and **must not** be interpreted as business-grade financial projections.

---

## 1. Target Series & Leakage-Prevention Design

- **Target Metric:** Monthly Recurring Revenue (`mrr_usd`) from `marts.vw_mrr_monthly` (`2023-01` `$4,684.00` through `2024-12` `$10,159,608.00`).
- **Chronological Splits (Zero Shuffling / Zero Leakage):**
  1. **Holdout Split (`18 / 6`):** Train on `2023-01`–`2024-06` (`18` months); evaluate on `2024-07`–`2024-12` (`6` months).
  2. **Expanding-Window 3-Month Horizon Backtest:** Train strictly on $y_{1..T}$ for origins $T \in \{12, 15, 18, 21\}$ and evaluate 3-step-ahead predictions $\hat{y}_{T+1..T+3}$ against actuals $y_{T+1..T+3}$ across 4 non-overlapping 3-month windows (`2024-01..2024-03`, `2024-04..2024-06`, `2024-07..2024-09`, `2024-10..2024-12`).
- All smoothing hyperparameters ($\alpha, \beta, \phi$) and polynomial coefficients are fitted **strictly inside each training window**.

---

## 2. Candidate Models Compared

| Model | Specification | Role |
| :--- | :--- | :--- |
| `Naive_Baseline` | $\hat{y}_{T+h} = y_T$ | Zero-growth benchmark |
| `Moving_Avg_3M` | $\hat{y}_{T+h} = \frac{1}{3}(y_T + y_{T-1} + y_{T-2})$ | Smoothed level baseline |
| `Holt_Linear_ES` | Double exponential smoothing ($\alpha, \beta \in (0, 1)$ fitted via L-BFGS-B minimizing training 1-step MSE) | Adaptive local linear trend |
| `Holt_Damped_ES` | Damped Holt's smoothing ($\phi \in [0.80, 0.99]$ fitted on training fold) | Conservative damped trend |
| `Quadratic_Trend` | Degree-2 OLS polynomial fitted on training month indices $t = 0\dots T-1$ | Global accelerating curvature baseline |

---

## 3. Observed Out-of-Sample Evaluation Results

### A. Expanding 3-Month Horizon Backtest (`4` Folds, `h = 1..3`)

| Model | Mean MAE (USD) | Mean RMSE (USD) | Mean MAPE (%) | RMSE vs. Naive Ratio |
| :--- | ---: | ---: | ---: | ---: |
| **`Holt_Linear_ES`** | **\$386,752.40** | **\$460,042.55** | **6.96%** | **0.299x** |
| `Holt_Damped_ES` | \$402,724.01 | \$478,920.50 | 7.31% | 0.311x |
| `Quadratic_Trend` | \$585,663.57 | \$642,448.34 | 10.26% | 0.417x |
| `Naive_Baseline` | \$1,391,414.83 | \$1,540,838.87 | 28.60% | 1.000x |
| `Moving_Avg_3M` | \$1,885,081.58 | \$1,998,175.22 | 39.78% | 1.297x |

### B. Holdout Split (`18` Train / `6` Test Months)

| Model | MAE (USD) | RMSE (USD) | MAPE (%) |
| :--- | ---: | ---: | ---: |
| `Quadratic_Trend` | \$1,231,952.12 | \$1,539,596.60 | 15.64% |
| `Holt_Linear_ES` | \$1,153,867.67 | \$1,553,813.05 | 13.96% |
| `Holt_Damped_ES` | \$1,220,605.85 | \$1,632,782.60 | 14.82% |
| `Naive_Baseline` | \$3,064,719.33 | \$3,630,094.74 | 39.94% |
| `Moving_Avg_3M` | \$3,612,494.33 | \$4,103,071.84 | 48.52% |

---

## 4. Exploratory 3-Month Forward Forecast (`2025-01`–`2025-03`)

Fitted on `2023-01`–`2024-12` using `Holt_Linear_ES` ($\alpha = 0.99$, $\beta = 0.99$), with parametric 80% / 95% intervals scaled by $\sigma_h = \text{RMSE}_{\text{backtest}} \sqrt{h/2}$:

| Month | `Holt_Linear_ES` (USD) | 80% PI (USD) | 95% PI (USD) | `Naive_Baseline` (USD) | `Holt_Damped_ES` (USD) |
| :--- | ---: | :---: | :---: | ---: | ---: |
| `2025-01` | \$11,851,100.14 | \$11,434,197 – \$12,268,004 | \$11,213,514 – \$12,488,687 | \$10,159,608.00 | \$11,833,848.10 |
| `2025-02` | \$13,546,034.69 | \$12,956,444 – \$14,135,625 | \$12,644,351 – \$14,447,718 | \$10,159,608.00 | \$13,494,890.46 |
| `2025-03` | \$15,240,969.24 | \$14,518,871 – \$15,963,067 | \$14,136,637 – \$16,345,301 | \$10,159,608.00 | \$15,139,322.40 |

---

## 5. Key Methodological Assumptions & Limitations

1. **Sample Size ($N = 24$):** Insufficient degrees of freedom for seasonal ARIMA or multi-year seasonality estimation.
2. **Synthetic Acceleration Artifact:** Because `807` paid subscriptions started in `2024-12` alone (synthetic uniform sampling over `[signup_date, 2024-12-31]`), `Holt_Linear_ES` extrapolates a steep `+$1.70M/month` linear slope. In real SaaS operations, cohort-driver or bottom-up pipeline models should replace pure univariate extrapolation.
3. **MAPE Boundary Guard:** `compute_forecast_metrics` returns `mape_pct = None` if any actual equals `0` to prevent infinite distortion.
