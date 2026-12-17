# Churn Model Validation & Heuristic Risk Gate — RevOps360

**Document Date:** `2026-12-17`  
**Implementation:** [churn_risk_scorer.py](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/models/churn_risk_scorer.py)  
**Outputs:** [churn_validation_gate.json](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/models/churn_validation_gate.json), [customer_risk_scores.csv](file:///c:/Users/nrnik/OneDrive/Desktop/RevOps360/analytics/models/customer_risk_scores.csv), `analytics/reports/figures/churn_heuristic_risk_distribution.html`

---

## 1. Validation Gate Decision: **`REJECT_SUPERVISED_CLASSIFIER`**

Per Day 4 Phase 4 governance, a formal validation gate inspected label availability, cross-table consistency, and causal temporal alignment before any supervised classifier was trained.

### Quantitative Gate Evidence (Queried from PostgreSQL `16.14`)

| Validation Criterion | Observed Measurement | Assessment |
| :--- | :--- | :--- |
| **Ending Permanent Account Churn (`2024-12`)** | **`0 / 500`** accounts (`0.00%`; only `2` temporary mid-period drops in `2023-11` & `2024-09`, both reactivated) | **Insufficient Positive Labels** at account level |
| **Cross-Source Churn Label Conflict (`DQ-003`)** | **`400 / 500` accounts (`80.0%`)** conflict across `accounts.churn_flag` (`110`), `subscriptions.churn_flag` (`312` accounts), and `churn_events` (`352` accounts) | **Ambiguous / Inconsistent Target** |
| **Support Ticket Temporal Causality** | **`1,077 / 2,000` (`53.85%`)** tickets have `submitted_at < account.signup_date` | **Severe Temporal Leakage / Non-Causal** |
| **Feature Usage Temporal Causality (`DQ-002`)** | **`13,198 / 25,000` (`52.79%`)** usage rows precede `account.signup_date`; **`19,432 / 25,000` (`77.73%`)** fall outside `[sub.start_date, sub.end_date]` | **Non-Causal Telemetry** |
| **Entity Join Granularity** | `fact_support_ticket` and `fact_churn_event` lack `subscription_id` | Cannot build causal pre-churn windows at subscription level |

**Decision:** Training a logistic regression, random forest, or gradient-boosted churn classifier on these tables would learn synthetic generation artifacts and leak post-outcome/pre-signup timestamps. Therefore, **no supervised classifier was trained or claimed**.

---

## 2. Fallback: Explainable Heuristic Customer Risk Index (`0–100`)

In place of an invalid probability classifier, RevOps360 implements a transparent, deterministic **Heuristic Customer Risk Index** (`is_calibrated_probability = False`, `score_type = 'heuristic_explainable_index'`) across all `500` accounts:

| Component | Max Points | Formula Basis |
| :--- | ---: | :--- |
| **Support Friction** | `25` | `min(10, escalated_tickets * 5) + min(8, high_urgent_tickets * 2) + min(7, max(0, (avg_resolution_hours - 36)/5))` (`0` if NULL) |
| **Product Errors & Low Breadth** | `25` | `min(15, error_rate_per_100_uses * 1.5) + (10 if distinct_features < 10 else 5 if < 20 else 0)` |
| **Subscription Instability & Refunds** | `30` | `min(15, (churned_paid_subs / lifetime_subs) * 30) + min(10, non_autorenew_paid_ratio * 10) + (5 if total_refund_usd > 0 else 0)` |
| **Monthly Billing & Short Tenure** | `20` | `min(10, monthly_billing_ratio * 10) + (10 if tenure_months < 6 else 5 if < 12 else 0)` |

### Triage Distribution (`500` Accounts, Mean `29.79`, Median `29.08`, Max `56.23`)

| Risk Tier (Operational Threshold) | Accounts | MRR Exposure (USD) | Mean Score |
| :--- | ---: | ---: | ---: |
| **High** (`>= 42.0`) | 34 | \$511,184.00 | 45.46 |
| **Medium** (`30.0 – 41.9`) | 188 | \$3,766,124.00 | 35.27 |
| **Low** (`< 30.0`) | 278 | \$5,882,300.00 | 24.18 |

> **Explicit Disclaimer:** The `0–100` heuristic score is an operational Customer Success prioritization index, **not** a calibrated probability of churn, and cannot be evaluated for AUC/precision-recall until true causal labels exist.

---

## 3. Data Required to Unlock Supervised Churn Modeling

1. **Unambiguous, Point-in-Time Account Termination Labels:** A single canonical account cancellation event/timestamp verified against zero active billing subscriptions.
2. **Causal Event Timestamps:** Support tickets and product usage events strictly generated at or after `account.signup_date` and within active subscription windows (`[start_date, end_date]`).
3. **Foreign Key Alignment:** `subscription_id` recorded on `support_tickets` and `churn_events` to enable leak-free rolling pre-churn feature windows (`t - 30d`, `t - 60d`, `t - 90d` prior to renewal/cutoff date).
4. **Invoice & Payment Failure History (`SRC-006`):** Failed payment attempts, dunning retries, and delinquency flags—historically the strongest real-world SaaS involuntary churn signals.
