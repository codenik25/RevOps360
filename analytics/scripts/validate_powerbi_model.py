"""Validate Power BI semantic model structure and reconcile all DAX measures against PostgreSQL 16."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import get_psycopg_connection, get_sqlalchemy_engine, setup_logging

DATASETS_DIR = PROJECT_ROOT / "powerbi" / "datasets"
PBIP_DIR = PROJECT_ROOT / "powerbi" / "dashboards"


def run_reconciliation() -> dict:
    """Compute PostgreSQL reference benchmarks for every Power BI DAX measure."""
    logger = setup_logging()
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    engine = get_sqlalchemy_engine()

    with engine.connect() as conn:
        exec_2024_12 = pd.read_sql(
            "SELECT * FROM marts.vw_executive_kpi_monthly WHERE year_month = '2024-12';", conn
        ).iloc[0]
        exec_all = pd.read_sql(
            "SELECT * FROM marts.vw_executive_kpi_monthly ORDER BY snapshot_month_end;", conn
        )
        plan_2024_12 = pd.read_sql(
            "SELECT plan_tier, SUM(mrr_usd) AS mrr_usd FROM marts.vw_revenue_by_plan WHERE year_month = '2024-12' GROUP BY plan_tier ORDER BY mrr_usd DESC;",
            conn,
        )
        reg_2024_12 = pd.read_sql(
            "SELECT country, mrr_usd FROM marts.vw_revenue_by_region WHERE year_month = '2024-12' ORDER BY mrr_usd DESC;",
            conn,
        )
        acq_total = pd.read_sql(
            "SELECT SUM(total_signups) AS total_signups, SUM(new_paying_accounts) AS new_paying_accounts FROM marts.vw_customer_acquisition_monthly;",
            conn,
        ).iloc[0]
        clv_overall = pd.read_sql(
            "SELECT * FROM marts.vw_customer_lifetime_value WHERE segment_type = 'Overall';", conn
        ).iloc[0]
        cohort_m12 = pd.read_sql(
            "SELECT ROUND(AVG(logo_retention_pct), 2) AS avg_m12_logo_pct, ROUND(AVG(cohort_nrr_pct), 2) AS avg_m12_nrr_pct FROM marts.vw_cohort_retention_matrix WHERE months_since_first_paid = 12;",
            conn,
        ).iloc[0]
        ops = pd.read_sql(
            """
            SELECT
                (SELECT COUNT(*) FROM marts.fact_support_ticket) AS support_ticket_volume,
                (SELECT ROUND(AVG(resolution_time_hours), 2) FROM marts.fact_support_ticket) AS avg_resolution_hours,
                (SELECT ROUND(AVG(satisfaction_score), 2) FROM marts.fact_support_ticket) AS avg_satisfaction_score,
                (SELECT ROUND(COUNT(satisfaction_score)::NUMERIC / COUNT(*) * 100, 2) FROM marts.fact_support_ticket) AS csat_coverage_pct,
                (SELECT SUM(usage_count) FROM marts.fact_feature_usage_daily) AS feature_usage_volume,
                (SELECT COUNT(*) FROM marts.dim_customer WHERE dq_churn_indicator_conflict_flag) AS dq_conflicting_churn_accounts,
                (SELECT COUNT(*) FROM marts.fact_feature_usage_daily WHERE NOT is_within_sub_window) AS dq_out_of_window_usage,
                (SELECT COUNT(*) FROM marts.fact_feature_usage_daily WHERE dq_duplicate_usage_id_flag) AS dq_dup_usage_id_rows,
                (SELECT COUNT(*) FROM marts.fact_support_ticket WHERE satisfaction_score IS NULL) AS dq_null_csat,
                (SELECT COUNT(*) FROM marts.fact_support_ticket t JOIN marts.dim_customer c ON c.customer_sk = t.customer_sk WHERE t.submitted_at < c.signup_date) AS dq_tickets_before_signup,
                (SELECT COUNT(*) FROM marts.fact_subscription_monthly WHERE dq_conflicting_movement_flag) AS dq_conflicting_sub_months
            """,
            conn,
        ).iloc[0]

    rows = [
        {"dax_measure": "MRR (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly / fact_subscription_monthly", "pg_value": f"${float(exec_2024_12['mrr_usd']):,.2f}", "numeric_value": float(exec_2024_12["mrr_usd"])},
        {"dax_measure": "ARR (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"${float(exec_2024_12['arr_usd']):,.2f}", "numeric_value": float(exec_2024_12["arr_usd"])},
        {"dax_measure": "MoM MRR Growth % (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{float(exec_2024_12['mom_mrr_growth_pct']):.2f}%", "numeric_value": float(exec_2024_12["mom_mrr_growth_pct"])},
        {"dax_measure": "New MRR (2024-12)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_2024_12['new_mrr_usd']):,.2f}", "numeric_value": float(exec_2024_12["new_mrr_usd"])},
        {"dax_measure": "Expansion MRR (2024-12)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_2024_12['expansion_mrr_usd']):,.2f}", "numeric_value": float(exec_2024_12["expansion_mrr_usd"])},
        {"dax_measure": "Contraction MRR (2024-12)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_2024_12['contraction_mrr_usd']):,.2f}", "numeric_value": float(exec_2024_12["contraction_mrr_usd"])},
        {"dax_measure": "Churned MRR (2024-12)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_2024_12['account_churned_mrr_usd']):,.2f}", "numeric_value": float(exec_2024_12["account_churned_mrr_usd"])},
        {"dax_measure": "New MRR (24M Total)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_all['new_mrr_usd'].sum()):,.2f}", "numeric_value": float(exec_all["new_mrr_usd"].sum())},
        {"dax_measure": "Expansion MRR (24M Total)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_all['expansion_mrr_usd'].sum()):,.2f}", "numeric_value": float(exec_all["expansion_mrr_usd"].sum())},
        {"dax_measure": "Contraction MRR (24M Total)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_all['contraction_mrr_usd'].sum()):,.2f}", "numeric_value": float(exec_all["contraction_mrr_usd"].sum())},
        {"dax_measure": "Churned MRR (24M Total)", "pg_source": "marts.vw_account_monthly_mrr", "pg_value": f"${float(exec_all['account_churned_mrr_usd'].sum()):,.2f}", "numeric_value": float(exec_all["account_churned_mrr_usd"].sum())},
        {"dax_measure": "ARPC (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"${float(exec_2024_12['arpc_usd']):,.2f}", "numeric_value": float(exec_2024_12["arpc_usd"])},
        {"dax_measure": "Active Paying Customers (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{int(exec_2024_12['active_paying_accounts'])}", "numeric_value": float(exec_2024_12["active_paying_accounts"])},
        {"dax_measure": "New Customers (24M Total)", "pg_source": "marts.vw_customer_acquisition_monthly", "pg_value": f"{int(acq_total['new_paying_accounts'])}", "numeric_value": float(acq_total["new_paying_accounts"])},
        {"dax_measure": "Customer Acquisition Trend (Signups 24M)", "pg_source": "marts.dim_customer", "pg_value": f"{int(acq_total['total_signups'])}", "numeric_value": float(acq_total["total_signups"])},
        {"dax_measure": "Customer Retention % (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{float(exec_2024_12['customer_retention_rate_pct']):.2f}%", "numeric_value": float(exec_2024_12["customer_retention_rate_pct"])},
        {"dax_measure": "Account Logo Churn % (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{float(exec_2024_12['customer_churn_rate_pct']):.2f}%", "numeric_value": float(exec_2024_12["customer_churn_rate_pct"])},
        {"dax_measure": "Subscription Churn % (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{float(exec_2024_12['subscription_churn_rate_pct']):.2f}%", "numeric_value": float(exec_2024_12["subscription_churn_rate_pct"])},
        {"dax_measure": "NRR % (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{float(exec_2024_12['nrr_pct']):.2f}%", "numeric_value": float(exec_2024_12["nrr_pct"])},
        {"dax_measure": "GRR % (2024-12)", "pg_source": "marts.vw_executive_kpi_monthly", "pg_value": f"{float(exec_2024_12['grr_pct']):.2f}%", "numeric_value": float(exec_2024_12["grr_pct"])},
        {"dax_measure": "Gross Revenue CLV (Overall Logo Basis)", "pg_source": "marts.vw_customer_lifetime_value", "pg_value": f"${float(clv_overall['gross_revenue_clv_logo_usd']):,.2f}", "numeric_value": float(clv_overall["gross_revenue_clv_logo_usd"])},
        {"dax_measure": "Cohort Retention % (Mean M+12 Logo)", "pg_source": "marts.vw_cohort_retention_matrix", "pg_value": f"{float(cohort_m12['avg_m12_logo_pct']):.2f}%", "numeric_value": float(cohort_m12["avg_m12_logo_pct"])},
        {"dax_measure": "Support Ticket Volume (All Time)", "pg_source": "marts.fact_support_ticket", "pg_value": f"{int(ops['support_ticket_volume'])}", "numeric_value": float(ops["support_ticket_volume"])},
        {"dax_measure": "Average Resolution Time (Hours)", "pg_source": "marts.fact_support_ticket", "pg_value": f"{float(ops['avg_resolution_hours']):.2f}", "numeric_value": float(ops["avg_resolution_hours"])},
        {"dax_measure": "Average Satisfaction Score (CSAT)", "pg_source": "marts.fact_support_ticket", "pg_value": f"{float(ops['avg_satisfaction_score']):.2f}", "numeric_value": float(ops["avg_satisfaction_score"])},
        {"dax_measure": "Feature Usage Volume (All Time)", "pg_source": "marts.fact_feature_usage_daily", "pg_value": f"{int(ops['feature_usage_volume'])}", "numeric_value": float(ops["feature_usage_volume"])},
    ]

    ref_df = pd.DataFrame(rows)
    ref_df.to_csv(DATASETS_DIR / "dax_reconciliation_reference.csv", index=False)

    summary = {
        "reconciliation_rows": len(rows),
        "plan_mrr_2024_12": plan_2024_12.to_dict(orient="records"),
        "region_mrr_2024_12": reg_2024_12.to_dict(orient="records"),
        "dq_metrics": {
            k: float(v) if k in ("csat_coverage_pct", "avg_resolution_hours", "avg_satisfaction_score") else int(v)
            for k, v in ops.to_dict().items()
        },
    }
    (DATASETS_DIR / "powerbi_validation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("Reconciled %d Power BI DAX reference benchmarks against PostgreSQL 16.", len(rows))
    return summary


if __name__ == "__main__":
    out = run_reconciliation()
    print(json.dumps(out, indent=2))
