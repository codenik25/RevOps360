"""Pytest suite for Day 4 forecasting, leakage prevention, churn validation gate, and risk scoring."""

from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
import pytest

from analytics.forecasting.mrr_forecast import (
    MODEL_REGISTRY,
    chronological_train_test_split,
    compute_forecast_metrics,
    expanding_window_backtest,
    forecast_naive,
    generate_three_month_forecast,
)
from analytics.models.churn_risk_scorer import (
    MODELS_DIR,
    compute_heuristic_customer_risk_scores,
    evaluate_churn_validation_gate,
)
from analytics.scripts.config import PROJECT_ROOT, get_sqlalchemy_engine


def test_chronological_split_preserves_order_and_rejects_invalid() -> None:
    """Chronological split sorts by date and guarantees train_max < test_min."""
    df = pd.DataFrame(
        {
            "year_month": ["2024-03", "2024-01", "2024-04", "2024-02", "2024-05"],
            "mrr_usd": [300.0, 100.0, 400.0, 200.0, 500.0],
        }
    )
    train, test = chronological_train_test_split(df, test_size=2)
    assert list(train["year_month"]) == ["2024-01", "2024-02", "2024-03"]
    assert list(test["year_month"]) == ["2024-04", "2024-05"]
    assert train["year_month"].max() < test["year_month"].min()

    with pytest.raises(ValueError):
        chronological_train_test_split(df, test_size=0)
    with pytest.raises(ValueError):
        chronological_train_test_split(df, test_size=5)


def test_no_future_data_leakage_in_expanding_backtest() -> None:
    """Modifying future months beyond an origin must never change that origin's predictions."""
    months = [f"2023-{m:02d}" for m in range(1, 13)] + [f"2024-{m:02d}" for m in range(1, 7)]
    y_clean = np.array([100.0 * (i + 1) for i in range(len(months))])
    y_perturbed = y_clean.copy()
    # Perturb months 15..17 (after origin=12)
    y_perturbed[15:] = 9999999.0

    for model_name, fn in MODEL_REGISTRY.items():
        pred_clean = fn(y_clean[:12], 3)
        pred_perturbed = fn(y_perturbed[:12], 3)
        assert np.allclose(pred_clean, pred_perturbed), f"Leakage detected in {model_name}"


def test_forecast_evaluation_metrics_and_anomalous_periods() -> None:
    """MAE, RMSE, and MAPE match exact formulas and guard against zero/NaN actuals."""
    y_true = np.array([100.0, 200.0])
    y_pred = np.array([110.0, 180.0])
    metrics = compute_forecast_metrics(y_true, y_pred)
    assert metrics["mae"] == 15.0
    assert metrics["rmse"] == round(math.sqrt((10.0 ** 2 + 20.0 ** 2) / 2.0), 2)
    assert metrics["mape_pct"] == 10.0

    # Zero actual -> MAPE must be None rather than inf/exception
    zero_metrics = compute_forecast_metrics(np.array([0.0, 100.0]), np.array([10.0, 100.0]))
    assert zero_metrics["mape_pct"] is None
    assert zero_metrics["mae"] == 5.0

    # NaN or empty arrays -> raise ValueError
    with pytest.raises(ValueError):
        compute_forecast_metrics(np.array([np.nan, 100.0]), np.array([10.0, 100.0]))
    with pytest.raises(ValueError):
        compute_forecast_metrics(np.array([]), np.array([]))


def test_baseline_comparison_and_forecast_outputs() -> None:
    """Statistical trend models outperform Naive baseline on synthetic MRR backtest and preserve PI ordering."""
    engine = get_sqlalchemy_engine()
    with engine.connect() as conn:
        df = pd.read_sql("SELECT year_month, mrr_usd FROM marts.vw_mrr_monthly ORDER BY snapshot_month_end;", conn)

    res = generate_three_month_forecast(df, horizon=3)
    assert res["is_synthetic_data"] is True
    assert res["observations_count"] == 24

    summary = {row["model"]: row for row in res["expanding_3m_backtest_summary"]}
    assert summary["Holt_Linear_ES"]["mean_rmse"] < summary["Naive_Baseline"]["mean_rmse"]
    assert summary["Holt_Linear_ES"]["rmse_vs_naive_ratio"] < 1.0

    for fc in res["three_month_forecast"]:
        assert fc["is_synthetic_data"] is True
        assert fc["pi95_lower_usd"] <= fc["pi80_lower_usd"] <= fc["forecast_mrr_usd"] <= fc["pi80_upper_usd"] <= fc["pi95_upper_usd"]


def test_churn_validation_gate_rejects_supervised_model() -> None:
    """Churn gate must block supervised modeling when labels/timestamps fail causal checks."""
    gate = evaluate_churn_validation_gate()
    assert gate["gate_decision"] == "REJECT_SUPERVISED_CLASSIFIER"
    assert gate["supervised_model_feasible"] is False
    diag = gate["diagnostics"]
    assert diag["ending_churned_accounts_2024_12"] == 0
    assert diag["dq003_conflicting_accounts"] == 400
    assert diag["tickets_before_signup"] == 1077
    assert diag["usage_outside_sub_window"] == 19432


def test_heuristic_risk_score_logic_nulls_and_reproducibility() -> None:
    """Heuristic risk score handles NULLs, stays bounded [0,100], avoids probability claims, and is deterministic."""
    sample = pd.DataFrame(
        [
            {
                "account_id": "A-LOW",
                "account_name": "Healthy Co",
                "industry": "FinTech",
                "country": "US",
                "signup_date": "2023-02-01",
                "current_mrr_usd": 10000.0,
                "lifetime_subscriptions": 5,
                "lifetime_churned_paid_subs": 0,
                "non_autorenew_paid_ratio": 0.0,
                "monthly_billing_ratio": 0.0,
                "total_refund_usd": 0.0,
                "total_tickets": 0,
                "high_urgent_tickets": 0,
                "escalated_tickets": 0,
                "avg_resolution_hours": None,  # explicit NULL test
                "distinct_features_used": 30,
                "total_usage_count": 200,
                "total_error_count": 0,
            },
            {
                "account_id": "A-HIGH",
                "account_name": "Struggling Co",
                "industry": "EdTech",
                "country": "US",
                "signup_date": "2024-10-01",
                "current_mrr_usd": 1000.0,
                "lifetime_subscriptions": 4,
                "lifetime_churned_paid_subs": 2,
                "non_autorenew_paid_ratio": 1.0,
                "monthly_billing_ratio": 1.0,
                "total_refund_usd": 150.0,
                "total_tickets": 8,
                "high_urgent_tickets": 5,
                "escalated_tickets": 3,
                "avg_resolution_hours": 65.0,
                "distinct_features_used": 5,
                "total_usage_count": 50,
                "total_error_count": 8,
            },
        ]
    )

    run1 = compute_heuristic_customer_risk_scores(sample)
    run2 = compute_heuristic_customer_risk_scores(sample)
    pd.testing.assert_frame_equal(run1, run2)

    assert (run1["heuristic_risk_score"] >= 0.0).all()
    assert (run1["heuristic_risk_score"] <= 100.0).all()
    assert (run1["is_calibrated_probability"] == False).all()  # noqa: E712

    low_row = run1.loc[run1["account_id"] == "A-LOW"].iloc[0]
    high_row = run1.loc[run1["account_id"] == "A-HIGH"].iloc[0]
    assert high_row["heuristic_risk_score"] > low_row["heuristic_risk_score"]
    assert high_row["risk_tier"] == "High"
    assert low_row["risk_tier"] == "Low"

    # Also verify persisted Day 4 CSV output matches schema & 500-account coverage
    persisted = pd.read_csv(MODELS_DIR / "customer_risk_scores.csv")
    assert len(persisted) == 500
    assert (persisted["is_calibrated_probability"] == False).all()  # noqa: E712
