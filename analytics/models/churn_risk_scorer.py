"""Churn modeling validation gate and explicitly labeled heuristic customer risk score.

IMPORTANT GOVERNANCE NOTICE:
- Validation Gate Result: SUPERVISED CHURN CLASSIFICATION REJECTED on Day 4.
- Reason: 0 permanent account churns at 2024-12, 80% cross-source churn-label conflict
  (DQ-003), 53.85% of support tickets submitted before account signup_date, and
  77.73% of feature usage outside subscription active windows (DQ-002).
- The heuristic risk index (0-100) implemented below is an explainable triage index
  ONLY and is NOT a calibrated probability of churn.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import get_psycopg_connection, get_sqlalchemy_engine, setup_logging

MODELS_DIR = PROJECT_ROOT / "analytics" / "models"
FIGURES_DIR = PROJECT_ROOT / "analytics" / "reports" / "figures"
REFERENCE_DATE = pd.Timestamp("2024-12-31")


def evaluate_churn_validation_gate() -> dict:
    """Assess label sufficiency, consistency, and causal temporal availability in PostgreSQL."""
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM marts.dim_customer;")
            total_accounts = int(cur.fetchone()[0])

            cur.execute("SELECT COUNT(*) FROM marts.vw_customer_health_360 WHERE current_active_paid_subs = 0;")
            ending_churned_accounts = int(cur.fetchone()[0])

            cur.execute("SELECT COALESCE(SUM(churned_paying_accounts), 0) FROM marts.vw_customer_churn_monthly;")
            mid_period_logo_churn_events = int(cur.fetchone()[0])

            cur.execute("SELECT COUNT(*) FROM marts.dim_customer WHERE dq_churn_indicator_conflict_flag;")
            dq003_conflicts = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COUNT(*), COUNT(*) FILTER (WHERE NOT is_trial AND churn_flag)
                FROM staging.stg_subscriptions;
                """
            )
            total_subs, churned_paid_subs = [int(x) for x in cur.fetchone()]

            cur.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (WHERE t.submitted_at < c.signup_date)
                FROM marts.fact_support_ticket t
                JOIN marts.dim_customer c ON c.customer_sk = t.customer_sk;
                """
            )
            total_tickets, tickets_before_signup = [int(x) for x in cur.fetchone()]

            cur.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (WHERE NOT u.is_within_sub_window),
                    COUNT(*) FILTER (WHERE d.full_date < c.signup_date)
                FROM marts.fact_feature_usage_daily u
                JOIN marts.dim_customer c ON c.customer_sk = u.customer_sk
                JOIN marts.dim_date d ON d.date_key = u.usage_date_key;
                """
            )
            total_usage, usage_outside_sub, usage_before_signup = [int(x) for x in cur.fetchone()]

    reasons_for_rejection = [
        f"Zero permanent account churns at 2024-12 ({ending_churned_accounts}/{total_accounts}); only {mid_period_logo_churn_events} temporary mid-period drops occurred and both reactivated.",
        f"Severe cross-table label conflict (DQ-003): {dq003_conflicts}/{total_accounts} ({dq003_conflicts/total_accounts*100:.1f}%) accounts disagree across accounts.churn_flag, subscriptions.churn_flag, and churn_events.",
        f"Non-causal support timestamps: {tickets_before_signup}/{total_tickets} ({tickets_before_signup/total_tickets*100:.2f}%) tickets occur BEFORE account signup_date.",
        f"Non-causal telemetry timestamps (DQ-002): {usage_before_signup}/{total_usage} ({usage_before_signup/total_usage*100:.2f}%) usage rows precede signup_date and {usage_outside_sub}/{total_usage} ({usage_outside_sub/total_usage*100:.2f}%) fall outside subscription active windows.",
        "Missing foreign keys: fact_churn_event and fact_support_ticket lack subscription_id, preventing deterministic subscription-level causal feature windows.",
    ]

    return {
        "gate_decision": "REJECT_SUPERVISED_CLASSIFIER",
        "supervised_model_feasible": False,
        "fallback_strategy": "Explainable Heuristic Customer Risk Index (0-100, uncalibrated triage score)",
        "diagnostics": {
            "total_accounts": total_accounts,
            "ending_churned_accounts_2024_12": ending_churned_accounts,
            "mid_period_temporary_logo_churns": mid_period_logo_churn_events,
            "dq003_conflicting_accounts": dq003_conflicts,
            "dq003_conflict_pct": round(dq003_conflicts / total_accounts * 100.0, 2),
            "total_subscriptions": total_subs,
            "churned_paid_subscriptions": churned_paid_subs,
            "total_tickets": total_tickets,
            "tickets_before_signup": tickets_before_signup,
            "tickets_before_signup_pct": round(tickets_before_signup / total_tickets * 100.0, 2),
            "total_usage_events": total_usage,
            "usage_outside_sub_window": usage_outside_sub,
            "usage_outside_sub_window_pct": round(usage_outside_sub / total_usage * 100.0, 2),
            "usage_before_signup": usage_before_signup,
            "usage_before_signup_pct": round(usage_before_signup / total_usage * 100.0, 2),
        },
        "rejection_reasons": reasons_for_rejection,
    }


def compute_heuristic_customer_risk_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Compute an explainable, deterministic heuristic risk index (0-100) per account.

    NOTE: Output is NOT a calibrated probability of churn (`is_calibrated_probability = False`).
    """
    required_cols = {
        "account_id",
        "account_name",
        "industry",
        "country",
        "signup_date",
        "current_mrr_usd",
        "lifetime_subscriptions",
        "lifetime_churned_paid_subs",
        "non_autorenew_paid_ratio",
        "monthly_billing_ratio",
        "total_refund_usd",
        "total_tickets",
        "high_urgent_tickets",
        "escalated_tickets",
        "avg_resolution_hours",
        "distinct_features_used",
        "total_usage_count",
        "total_error_count",
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns for heuristic scoring: {sorted(missing)}")

    out = df.copy()
    signup_ts = pd.to_datetime(out["signup_date"])
    out["tenure_months"] = ((REFERENCE_DATE - signup_ts).dt.days / 30.4375).clip(lower=0.0).round(2)

    records: list[dict] = []
    for row in out.itertuples(index=False):
        # 1. Support Friction (0 - 25 pts)
        esc_pts = min(10.0, float(row.escalated_tickets) * 5.0)
        urg_pts = min(8.0, float(row.high_urgent_tickets) * 2.0)
        res_hrs = 0.0 if (row.avg_resolution_hours is None or pd.isna(row.avg_resolution_hours)) else float(row.avg_resolution_hours)
        sla_pts = min(7.0, max(0.0, (res_hrs - 36.0) / 5.0)) if res_hrs > 0 else 0.0
        support_score = round(esc_pts + urg_pts + sla_pts, 2)

        # 2. Product Error & Feature Breadth (0 - 25 pts)
        usage_cnt = max(0, int(row.total_usage_count))
        err_cnt = max(0, int(row.total_error_count))
        err_rate_100 = (err_cnt / usage_cnt * 100.0) if usage_cnt > 0 else 0.0
        err_pts = min(15.0, err_rate_100 * 1.5)
        feat_cnt = int(row.distinct_features_used)
        breadth_pts = 10.0 if feat_cnt < 10 else (5.0 if feat_cnt < 20 else 0.0)
        product_score = round(err_pts + breadth_pts, 2)

        # 3. Subscription Instability & Refunds (0 - 30 pts)
        life_subs = max(1, int(row.lifetime_subscriptions))
        churn_sub_ratio = float(row.lifetime_churned_paid_subs) / life_subs
        sub_churn_pts = min(15.0, churn_sub_ratio * 30.0)
        non_ar_pts = min(10.0, float(row.non_autorenew_paid_ratio) * 10.0)
        refund_pts = 5.0 if float(row.total_refund_usd) > 0 else 0.0
        sub_score = round(sub_churn_pts + non_ar_pts + refund_pts, 2)

        # 4. Contract & Tenure Exposure (0 - 20 pts)
        monthly_pts = min(10.0, float(row.monthly_billing_ratio) * 10.0)
        tenure_pts = 10.0 if row.tenure_months < 6.0 else (5.0 if row.tenure_months < 12.0 else 0.0)
        contract_score = round(monthly_pts + tenure_pts, 2)

        total_score = round(min(100.0, support_score + product_score + sub_score + contract_score), 2)
        # Operational triage thresholds (top ~7% High >= 42, Medium 30-41.9, Low < 30)
        risk_tier = "High" if total_score >= 42.0 else ("Medium" if total_score >= 30.0 else "Low")

        # Top explainable drivers
        component_map = {
            "support_friction": support_score,
            "product_errors_low_breadth": product_score,
            "subscription_instability_refunds": sub_score,
            "monthly_billing_short_tenure": contract_score,
        }
        top_drivers = ", ".join(
            f"{k}({v:.1f})" for k, v in sorted(component_map.items(), key=lambda x: x[1], reverse=True)[:2]
        )

        records.append(
            {
                "account_id": row.account_id,
                "account_name": row.account_name,
                "industry": row.industry,
                "country": row.country,
                "tenure_months": row.tenure_months,
                "current_mrr_usd": round(float(row.current_mrr_usd), 2),
                "support_friction_score": support_score,
                "product_signal_score": product_score,
                "subscription_instability_score": sub_score,
                "contract_tenure_score": contract_score,
                "heuristic_risk_score": total_score,
                "risk_tier": risk_tier,
                "top_risk_drivers": top_drivers,
                "score_type": "heuristic_explainable_index",
                "is_calibrated_probability": False,
            }
        )

    return pd.DataFrame(records).sort_values(["heuristic_risk_score", "current_mrr_usd"], ascending=[False, False]).reset_index(drop=True)


def run_churn_risk_pipeline() -> dict:
    """Execute validation gate, compute heuristic risk scores, and save outputs & visual."""
    logger = setup_logging()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    gate_report = evaluate_churn_validation_gate()
    logger.warning("Churn Validation Gate Decision: %s", gate_report["gate_decision"])

    engine = get_sqlalchemy_engine()
    with engine.connect() as conn:
        health_df = pd.read_sql("SELECT * FROM marts.vw_customer_health_360;", conn)
        sub_agg = pd.read_sql(
            """
            SELECT
                account_id,
                AVG(CASE WHEN NOT auto_renew_flag THEN 1.0 ELSE 0.0 END) AS non_autorenew_paid_ratio,
                AVG(CASE WHEN billing_frequency = 'monthly' THEN 1.0 ELSE 0.0 END) AS monthly_billing_ratio
            FROM staging.stg_subscriptions
            WHERE NOT is_trial
            GROUP BY account_id;
            """,
            conn,
        )

    merged = health_df.merge(sub_agg, on="account_id", how="left").fillna(
        {"non_autorenew_paid_ratio": 0.0, "monthly_billing_ratio": 0.0}
    )
    scores_df = compute_heuristic_customer_risk_scores(merged)
    scores_df.to_csv(MODELS_DIR / "customer_risk_scores.csv", index=False)

    tier_summary = (
        scores_df.groupby("risk_tier", as_index=False)
        .agg(
            account_count=("account_id", "count"),
            total_mrr_at_exposure_usd=("current_mrr_usd", "sum"),
            avg_risk_score=("heuristic_risk_score", "mean"),
        )
        .round(2)
    )

    gate_report["heuristic_risk_summary"] = {
        "accounts_scored": int(len(scores_df)),
        "mean_risk_score": round(float(scores_df["heuristic_risk_score"].mean()), 2),
        "median_risk_score": round(float(scores_df["heuristic_risk_score"].median()), 2),
        "tier_breakdown": tier_summary.to_dict(orient="records"),
    }
    (MODELS_DIR / "churn_validation_gate.json").write_text(json.dumps(gate_report, indent=2), encoding="utf-8")

    # Save Altair risk score distribution chart
    chart = (
        alt.Chart(scores_df[["account_id", "heuristic_risk_score", "risk_tier", "industry", "current_mrr_usd"]])
        .mark_bar()
        .encode(
            x=alt.X("heuristic_risk_score:Q", bin=alt.Bin(step=5), title="Heuristic Customer Risk Score (0-100, Uncalibrated)"),
            y=alt.Y("count():Q", title="Number of Accounts"),
            color=alt.Color("risk_tier:N", scale=alt.Scale(domain=["Low", "Medium", "High"], range=["#2ca02c", "#ff7f0e", "#d62728"])),
            tooltip=["risk_tier", "count()"],
        )
        .properties(title="Distribution of Explainable Heuristic Risk Scores (Not a Calibrated Churn Probability)", width=680, height=320)
    )
    chart.save(str(FIGURES_DIR / "churn_heuristic_risk_distribution.html"))
    logger.info("Saved heuristic risk scores for %d accounts.", len(scores_df))
    return gate_report


if __name__ == "__main__":
    res = run_churn_risk_pipeline()
    print(json.dumps(res, indent=2))
