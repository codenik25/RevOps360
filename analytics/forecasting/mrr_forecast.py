"""Exploratory 3-month MRR forecasting with chronological backtesting and leakage guards.

IMPORTANT GOVERNANCE NOTICE:
- Underlying data is the synthetic RavenStack SaaS dataset (N = 24 monthly observations).
- Outputs are exploratory benchmarks only and do NOT represent business-grade accuracy
  or real company financial projections.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable

import altair as alt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import get_sqlalchemy_engine, setup_logging

FORECAST_DIR = PROJECT_ROOT / "analytics" / "forecasting"
FIGURES_DIR = PROJECT_ROOT / "analytics" / "reports" / "figures"


def compute_forecast_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float | None]:
    """Compute MAE, RMSE, and MAPE (undefined/None if any actual value is zero)."""
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    if len(y_t) == 0 or len(y_t) != len(y_p):
        raise ValueError("y_true and y_pred must be non-empty arrays of equal length.")
    if np.isnan(y_t).any() or np.isnan(y_p).any():
        raise ValueError("NaN values are not allowed in forecast evaluation.")

    errors = y_t - y_p
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    if np.any(y_t == 0):
        mape = None
    else:
        mape = float(np.mean(np.abs(errors / y_t)) * 100.0)
    return {"mae": round(mae, 2), "rmse": round(rmse, 2), "mape_pct": round(mape, 2) if mape is not None else None}


def chronological_train_test_split(
    df: pd.DataFrame, test_size: int = 6, date_col: str = "year_month"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a time-ordered DataFrame chronologically without shuffling or future leakage."""
    ordered = df.sort_values(date_col).reset_index(drop=True)
    if test_size <= 0 or test_size >= len(ordered):
        raise ValueError("test_size must be strictly between 0 and len(df).")
    train = ordered.iloc[:-test_size].copy()
    test = ordered.iloc[-test_size:].copy()
    assert train[date_col].max() < test[date_col].min(), "Chronological ordering violated."
    return train, test


def forecast_naive(train_y: np.ndarray, horizon: int) -> np.ndarray:
    """Baseline 1: Last observed training value carried forward."""
    return np.full(horizon, float(train_y[-1]), dtype=float)


def forecast_moving_average(train_y: np.ndarray, horizon: int, window: int = 3) -> np.ndarray:
    """Baseline 2: Mean of the last `window` training observations carried forward."""
    w = min(window, len(train_y))
    val = float(np.mean(train_y[-w:]))
    return np.full(horizon, val, dtype=float)


def _holt_fit_predict(train_y: np.ndarray, horizon: int, damped: bool = False) -> tuple[np.ndarray, np.ndarray, dict]:
    """Fit Holt's Linear (or Damped) Exponential Smoothing strictly on train_y."""
    y = np.asarray(train_y, dtype=float)
    n = len(y)
    if n < 3:
        preds = forecast_naive(y, horizon)
        return preds, np.zeros(n), {"alpha": 1.0, "beta": 0.0, "phi": 1.0}

    def simulate(alpha: float, beta: float, phi: float) -> tuple[np.ndarray, float, float]:
        level = y[0]
        trend = y[1] - y[0]
        fitted = np.zeros(n, dtype=float)
        fitted[0] = level
        for t in range(1, n):
            one_step = level + phi * trend
            fitted[t] = one_step
            new_level = alpha * y[t] + (1.0 - alpha) * (level + phi * trend)
            new_trend = beta * (new_level - level) + (1.0 - beta) * (phi * trend)
            level, trend = new_level, new_trend
        return fitted, level, trend

    def objective(params):
        alpha, beta = params[0], params[1]
        phi = params[2] if damped else 1.0
        fitted, _, _ = simulate(alpha, beta, phi)
        return float(np.mean((y[1:] - fitted[1:]) ** 2))

    x0 = [0.6, 0.4, 0.92] if damped else [0.6, 0.4]
    bounds = [(0.05, 0.99), (0.01, 0.99), (0.80, 0.99)] if damped else [(0.05, 0.99), (0.01, 0.99)]
    res = minimize(objective, x0=x0, bounds=bounds, method="L-BFGS-B")
    alpha = float(res.x[0])
    beta = float(res.x[1])
    phi = float(res.x[2]) if damped else 1.0

    fitted, level, trend = simulate(alpha, beta, phi)
    preds = np.zeros(horizon, dtype=float)
    phi_sum = 0.0
    for h in range(1, horizon + 1):
        phi_sum += phi ** h
        preds[h - 1] = max(0.0, level + phi_sum * trend)

    residuals = y[1:] - fitted[1:]
    return preds, residuals, {"alpha": round(alpha, 4), "beta": round(beta, 4), "phi": round(phi, 4)}


def forecast_holt_linear(train_y: np.ndarray, horizon: int) -> np.ndarray:
    preds, _, _ = _holt_fit_predict(train_y, horizon, damped=False)
    return preds


def forecast_holt_damped(train_y: np.ndarray, horizon: int) -> np.ndarray:
    preds, _, _ = _holt_fit_predict(train_y, horizon, damped=True)
    return preds


def forecast_quadratic_trend(train_y: np.ndarray, horizon: int) -> np.ndarray:
    """Quadratic polynomial OLS trend fitted strictly on training time indices."""
    y = np.asarray(train_y, dtype=float)
    n = len(y)
    t_train = np.arange(n, dtype=float)
    coeffs = np.polyfit(t_train, y, deg=2)
    t_future = np.arange(n, n + horizon, dtype=float)
    preds = np.polyval(coeffs, t_future)
    return np.maximum(0.0, preds)


MODEL_REGISTRY: dict[str, Callable[[np.ndarray, int], np.ndarray]] = {
    "Naive_Baseline": forecast_naive,
    "Moving_Avg_3M": forecast_moving_average,
    "Holt_Linear_ES": forecast_holt_linear,
    "Holt_Damped_ES": forecast_holt_damped,
    "Quadratic_Trend": forecast_quadratic_trend,
}


def expanding_window_backtest(
    df: pd.DataFrame,
    horizon: int = 3,
    min_train_size: int = 12,
    target_col: str = "mrr_usd",
    date_col: str = "year_month",
) -> pd.DataFrame:
    """Evaluate 3-month horizon forecasts across chronological expanding origins without leakage."""
    ordered = df.sort_values(date_col).reset_index(drop=True)
    y = ordered[target_col].astype(float).to_numpy()
    dates = ordered[date_col].tolist()

    if len(y) < min_train_size + horizon:
        raise ValueError("Series too short for requested min_train_size and horizon.")

    records: list[dict] = []
    for origin in range(min_train_size, len(y) - horizon + 1, horizon):
        train_y = y[:origin]
        test_y = y[origin : origin + horizon]
        origin_ym = dates[origin - 1]
        test_yms = dates[origin : origin + horizon]

        for model_name, fn in MODEL_REGISTRY.items():
            preds = fn(train_y, horizon)
            metrics = compute_forecast_metrics(test_y, preds)
            records.append(
                {
                    "origin_month": origin_ym,
                    "eval_window": f"{test_yms[0]}..{test_yms[-1]}",
                    "train_months": origin,
                    "model": model_name,
                    "mae": metrics["mae"],
                    "rmse": metrics["rmse"],
                    "mape_pct": metrics["mape_pct"],
                }
            )

    return pd.DataFrame(records)


def generate_three_month_forecast(df: pd.DataFrame, horizon: int = 3) -> dict:
    """Run holdout (18/6), expanding 3M backtest, and 3-month forward forecast (2025-01..2025-03)."""
    FORECAST_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    ordered = df.sort_values("year_month").reset_index(drop=True)
    y_all = ordered["mrr_usd"].astype(float).to_numpy()

    # 1. Holdout split: 18 train / 6 test
    train_df, test_df = chronological_train_test_split(ordered, test_size=6)
    train_y = train_df["mrr_usd"].astype(float).to_numpy()
    test_y = test_df["mrr_usd"].astype(float).to_numpy()

    holdout_rows: list[dict] = []
    for model_name, fn in MODEL_REGISTRY.items():
        preds = fn(train_y, len(test_y))
        m = compute_forecast_metrics(test_y, preds)
        holdout_rows.append({"split": "holdout_18_train_6_test", "model": model_name, **m})
    holdout_df = pd.DataFrame(holdout_rows).sort_values("rmse")

    # 2. Expanding-window 3-month horizon backtest (origins at 12, 15, 18, 21)
    bt_df = expanding_window_backtest(ordered, horizon=horizon, min_train_size=12)
    bt_summary = (
        bt_df.groupby("model", as_index=False)
        .agg(
            mean_mae=("mae", "mean"),
            mean_rmse=("rmse", "mean"),
            mean_mape_pct=("mape_pct", "mean"),
            folds=("origin_month", "count"),
        )
        .sort_values("mean_rmse")
        .round(2)
    )

    naive_rmse = float(bt_summary.loc[bt_summary["model"] == "Naive_Baseline", "mean_rmse"].iloc[0])
    bt_summary["rmse_vs_naive_ratio"] = (bt_summary["mean_rmse"] / naive_rmse).round(3)

    best_model = str(bt_summary.iloc[0]["model"])

    # 3. Fit models on full 24-month history for exploratory 3-month outlook (2025-01..2025-03)
    last_month = pd.Period(ordered["year_month"].iloc[-1], freq="M")
    future_months = [str(last_month + h) for h in range(1, horizon + 1)]

    holt_lin_preds, holt_lin_res, holt_lin_params = _holt_fit_predict(y_all, horizon, damped=False)
    holt_damp_preds, holt_damp_res, holt_damp_params = _holt_fit_predict(y_all, horizon, damped=True)
    quad_preds = forecast_quadratic_trend(y_all, horizon)
    naive_preds = forecast_naive(y_all, horizon)
    ma3_preds = forecast_moving_average(y_all, horizon)

    # Prediction intervals for selected best statistical model using backtest RMSE when available
    selected_rmse = float(bt_summary.loc[bt_summary["model"] == best_model, "mean_rmse"].iloc[0])
    selected_preds = MODEL_REGISTRY[best_model](y_all, horizon)

    forecast_rows: list[dict] = []
    for idx, ym in enumerate(future_months):
        h = idx + 1
        sigma_h = selected_rmse * math.sqrt(h / 2.0)  # scaled horizon uncertainty from 3M backtest RMSE
        pt = float(selected_preds[idx])
        forecast_rows.append(
            {
                "year_month": ym,
                "horizon_step": h,
                "selected_model": best_model,
                "forecast_mrr_usd": round(pt, 2),
                "pi80_lower_usd": round(max(0.0, pt - 1.2816 * sigma_h), 2),
                "pi80_upper_usd": round(pt + 1.2816 * sigma_h, 2),
                "pi95_lower_usd": round(max(0.0, pt - 1.9600 * sigma_h), 2),
                "pi95_upper_usd": round(pt + 1.9600 * sigma_h, 2),
                "naive_baseline_usd": round(float(naive_preds[idx]), 2),
                "ma3_baseline_usd": round(float(ma3_preds[idx]), 2),
                "holt_linear_usd": round(float(holt_lin_preds[idx]), 2),
                "holt_damped_usd": round(float(holt_damp_preds[idx]), 2),
                "quadratic_trend_usd": round(float(quad_preds[idx]), 2),
                "is_synthetic_data": True,
            }
        )
    fc_df = pd.DataFrame(forecast_rows)

    # Save CSV/JSON outputs
    bt_df.to_csv(FORECAST_DIR / "backtest_folds.csv", index=False)
    bt_summary.to_csv(FORECAST_DIR / "backtest_metrics.csv", index=False)
    fc_df.to_csv(FORECAST_DIR / "three_month_mrr_forecast.csv", index=False)

    # Build Altair Forecast Chart (Historical + Forecast + 95% PI band)
    hist_plot = pd.DataFrame(
        {
            "year_month": ordered["year_month"],
            "mrr_usd": ordered["mrr_usd"].astype(float),
            "series": "Historical Actual (Synthetic)",
            "lower_95": ordered["mrr_usd"].astype(float),
            "upper_95": ordered["mrr_usd"].astype(float),
        }
    )
    fc_plot = pd.DataFrame(
        {
            "year_month": fc_df["year_month"],
            "mrr_usd": fc_df["forecast_mrr_usd"],
            "series": f"3M Forecast ({best_model})",
            "lower_95": fc_df["pi95_lower_usd"],
            "upper_95": fc_df["pi95_upper_usd"],
        }
    )
    plot_df = pd.concat([hist_plot, fc_plot], ignore_index=True)

    band = (
        alt.Chart(fc_plot)
        .mark_area(opacity=0.22, color="#ff7f0e")
        .encode(
            x=alt.X("year_month:N", title="Month"),
            y=alt.Y("lower_95:Q", title="MRR (USD)"),
            y2="upper_95:Q",
            tooltip=["year_month", "lower_95", "mrr_usd", "upper_95"],
        )
    )
    line = (
        alt.Chart(plot_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("year_month:N", title="Month"),
            y=alt.Y("mrr_usd:Q", title="MRR (USD)"),
            color="series:N",
            tooltip=["year_month", "series", "mrr_usd"],
        )
    )
    chart = (band + line).properties(
        title="Exploratory 3-Month MRR Forecast (SYNTHETIC RavenStack Data, N=24)",
        width=720,
        height=340,
    )
    chart.save(str(FIGURES_DIR / "mrr_3month_forecast.html"))

    payload = {
        "warning": "EXPLORATORY FORECAST ON SYNTHETIC DATA (N=24 MONTHS). NOT BUSINESS-GRADE ACCURACY.",
        "is_synthetic_data": True,
        "observations_count": int(len(ordered)),
        "history_range": f"{ordered['year_month'].iloc[0]}..{ordered['year_month'].iloc[-1]}",
        "selected_model_by_3m_backtest_rmse": best_model,
        "holt_linear_params": holt_lin_params,
        "holt_damped_params": holt_damp_params,
        "holdout_18_6_metrics": holdout_df.to_dict(orient="records"),
        "expanding_3m_backtest_summary": bt_summary.to_dict(orient="records"),
        "three_month_forecast": forecast_rows,
    }
    (FORECAST_DIR / "forecast_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    logger = setup_logging()
    engine = get_sqlalchemy_engine()
    with engine.connect() as conn:
        df = pd.read_sql("SELECT year_month, mrr_usd FROM marts.vw_mrr_monthly ORDER BY snapshot_month_end;", conn)
    res = generate_three_month_forecast(df, horizon=3)
    logger.info("Forecasting complete. Best 3M backtest model: %s", res["selected_model_by_3m_backtest_rmse"])
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
