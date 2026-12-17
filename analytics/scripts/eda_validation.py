"""Reproducible Day 4 pre-analysis validation, EDA metrics, and Altair chart generator."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import get_sqlalchemy_engine, setup_logging

FIGURES_DIR = PROJECT_ROOT / "analytics" / "reports" / "figures"
EDA_SUMMARY_PATH = PROJECT_ROOT / "analytics" / "reports" / "eda_validation_summary.json"


def _altair_safe(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Subset DataFrame and cast date/Decimal types for clean Vega-Lite serialization."""
    sub = df[cols].copy()
    for c in sub.columns:
        if sub[c].dtype == "object":
            sub[c] = sub[c].apply(
                lambda x: float(x) if hasattr(x, "as_tuple") else (str(x) if x is not None else None)
            )
    return sub


def run_eda_and_validation() -> dict:
    """Query PostgreSQL marts/staging, validate anomalies, and save Altair charts & JSON summary."""
    logger = setup_logging()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    engine = get_sqlalchemy_engine()

    with engine.connect() as conn:
        exec_df = pd.read_sql("SELECT * FROM marts.vw_executive_kpi_monthly ORDER BY snapshot_month_end;", conn)
        plan_df = pd.read_sql(
            "SELECT * FROM marts.vw_revenue_by_plan WHERE snapshot_month_end = (SELECT MAX(snapshot_month_end) FROM marts.vw_revenue_by_plan);",
            conn,
        )
        reg_df = pd.read_sql(
            "SELECT * FROM marts.vw_revenue_by_region WHERE snapshot_month_end = (SELECT MAX(snapshot_month_end) FROM marts.vw_revenue_by_region);",
            conn,
        )
        health_df = pd.read_sql("SELECT * FROM marts.vw_customer_health_360;", conn)
        cohort_df = pd.read_sql("SELECT * FROM marts.vw_cohort_retention_matrix;", conn)
        usage_df = pd.read_sql("SELECT * FROM marts.vw_feature_usage_analysis;", conn)
        ticket_df = pd.read_sql("SELECT * FROM marts.vw_support_ticket_analysis;", conn)
        subs_df = pd.read_sql("SELECT * FROM staging.stg_subscriptions;", conn)
        churn_df = pd.read_sql("SELECT * FROM marts.fact_churn_event;", conn)

    # 1. Pre-analysis validation summary
    exec_df["waterfall_diff"] = (
        exec_df["new_mrr_usd"]
        + exec_df["expansion_mrr_usd"]
        + exec_df["reactivated_mrr_usd"]
        - exec_df["contraction_mrr_usd"]
        - exec_df["account_churned_mrr_usd"]
        - exec_df["net_new_mrr_usd"]
    ).abs()

    dec_2024 = exec_df.loc[exec_df["year_month"] == "2024-12"].iloc[0]
    paid_subs = subs_df.loc[~subs_df["is_trial"]].copy()
    paid_subs["start_ym"] = pd.to_datetime(paid_subs["start_date"]).dt.to_period("M").astype(str)
    starts_by_month = paid_subs.groupby("start_ym").agg(
        started_paid_subs=("subscription_id", "count"),
        started_paid_mrr=("mrr_amount_usd", "sum"),
        eventually_churned=("churn_flag", "sum"),
    ).reset_index()

    dec_starts = starts_by_month.loc[starts_by_month["start_ym"] == "2024-12"].iloc[0]

    # 2. Generate Altair interactive charts (saved as HTML in analytics/reports/figures/)
    alt.data_transformers.disable_max_rows()

    chart_mrr = (
        alt.Chart(_altair_safe(exec_df, ["year_month", "mrr_usd", "arr_usd", "active_paying_accounts", "mom_mrr_growth_pct"]))
        .mark_area(line={"color": "#1f77b4"}, color="#1f77b4", fillOpacity=0.25)
        .encode(
            x=alt.X("year_month:N", title="Month"),
            y=alt.Y("mrr_usd:Q", title="MRR (USD)"),
            tooltip=["year_month", "mrr_usd", "arr_usd", "active_paying_accounts", "mom_mrr_growth_pct"],
        )
        .properties(title="RevOps360 Monthly Recurring Revenue (Synthetic RavenStack, 2023-01 to 2024-12)", width=700, height=320)
    )
    chart_mrr.save(str(FIGURES_DIR / "eda_mrr_trend.html"))

    waterfall_long = _altair_safe(
        exec_df, ["year_month", "new_mrr_usd", "expansion_mrr_usd", "contraction_mrr_usd", "account_churned_mrr_usd"]
    ).melt(
        id_vars=["year_month"],
        value_vars=["new_mrr_usd", "expansion_mrr_usd", "contraction_mrr_usd", "account_churned_mrr_usd"],
        var_name="movement",
        value_name="mrr_usd",
    )
    chart_wf = (
        alt.Chart(waterfall_long)
        .mark_bar()
        .encode(
            x=alt.X("year_month:N", title="Month"),
            y=alt.Y("mrr_usd:Q", title="MRR Movement (USD)"),
            color="movement:N",
            tooltip=["year_month", "movement", "mrr_usd"],
        )
        .properties(title="Monthly MRR Movement Components (New, Expansion, Contraction, Churn)", width=700, height=320)
    )
    chart_wf.save(str(FIGURES_DIR / "eda_mrr_movements.html"))

    chart_plan = (
        alt.Chart(_altair_safe(plan_df, ["plan_tier", "billing_frequency", "active_paid_subscriptions", "mrr_usd", "mrr_share_pct"]))
        .mark_bar()
        .encode(
            x=alt.X("plan_tier:N", sort=["Enterprise", "Pro", "Basic"], title="Plan Tier"),
            y=alt.Y("mrr_usd:Q", title="Dec 2024 MRR (USD)"),
            color="billing_frequency:N",
            tooltip=["plan_tier", "billing_frequency", "active_paid_subscriptions", "mrr_usd", "mrr_share_pct"],
        )
        .properties(title="December 2024 MRR by Plan Tier & Billing Frequency", width=500, height=300)
    )
    chart_plan.save(str(FIGURES_DIR / "eda_revenue_by_plan.html"))

    chart_reg = (
        alt.Chart(_altair_safe(reg_df, ["country", "active_paying_accounts", "mrr_usd", "arpc_usd", "mrr_share_pct"]))
        .mark_bar(color="#2ca02c")
        .encode(
            x=alt.X("country:N", sort="-y", title="Country"),
            y=alt.Y("mrr_usd:Q", title="Dec 2024 MRR (USD)"),
            tooltip=["country", "active_paying_accounts", "mrr_usd", "arpc_usd", "mrr_share_pct"],
        )
        .properties(title="December 2024 MRR by Country", width=500, height=300)
    )
    chart_reg.save(str(FIGURES_DIR / "eda_revenue_by_region.html"))

    chart_cohort = (
        alt.Chart(_altair_safe(cohort_df, ["cohort_year_month", "months_since_first_paid", "cohort_paying_accounts", "retained_paying_accounts", "logo_retention_pct", "cohort_nrr_pct"]))
        .mark_rect()
        .encode(
            x=alt.X("months_since_first_paid:O", title="Months Since First Paid"),
            y=alt.Y("cohort_year_month:N", title="First-Paid Cohort"),
            color=alt.Color("cohort_nrr_pct:Q", title="Cohort NRR %", scale=alt.Scale(scheme="blues")),
            tooltip=["cohort_year_month", "months_since_first_paid", "cohort_paying_accounts", "retained_paying_accounts", "logo_retention_pct", "cohort_nrr_pct"],
        )
        .properties(title="Monthly Customer Cohort Net Dollar Retention (%) Matrix", width=700, height=400)
    )
    chart_cohort.save(str(FIGURES_DIR / "eda_cohort_nrr_heatmap.html"))

    chart_starts = (
        alt.Chart(_altair_safe(starts_by_month, ["start_ym", "started_paid_subs", "started_paid_mrr", "eventually_churned"]))
        .mark_bar(color="#ff7f0e")
        .encode(
            x=alt.X("start_ym:N", title="Subscription Start Month"),
            y=alt.Y("started_paid_subs:Q", title="New Paid Subscriptions Started"),
            tooltip=["start_ym", "started_paid_subs", "started_paid_mrr", "eventually_churned"],
        )
        .properties(title="Synthetic Right-Boundary Surge: Monthly Paid Subscription Starts", width=700, height=300)
    )
    chart_starts.save(str(FIGURES_DIR / "eda_paid_sub_starts_surge.html"))

    summary = {
        "data_classification": "SYNTHETIC (RavenStack SaaS Dataset, MIT License)",
        "pre_analysis_validation": {
            "months_observed": int(len(exec_df)),
            "max_waterfall_reconciliation_diff_usd": float(exec_df["waterfall_diff"].max()),
            "dec_2024_mrr_usd": float(dec_2024["mrr_usd"]),
            "dec_2024_arr_usd": float(dec_2024["arr_usd"]),
            "dec_2024_mom_growth_pct": float(dec_2024["mom_mrr_growth_pct"]),
            "dec_2024_active_paying_accounts": int(dec_2024["active_paying_accounts"]),
            "dec_2024_active_paid_subscriptions": int(dec_2024["active_paid_subscriptions"]),
            "dec_2024_started_paid_subs": int(dec_starts["started_paid_subs"]),
            "dec_2024_started_paid_mrr_usd": float(dec_starts["started_paid_mrr"]),
            "avg_total_paid_subs_per_account": round(float(len(paid_subs) / health_df["customer_sk"].nunique()), 2),
            "avg_open_paid_subs_per_account": round(float(health_df["current_active_paid_subs"].mean()), 2),
        },
        "eda_highlights": {
            "accounts_total": int(len(health_df)),
            "current_mrr_mean_per_account": round(float(health_df["current_mrr_usd"].mean()), 2),
            "current_mrr_median_per_account": round(float(health_df["current_mrr_usd"].median()), 2),
            "current_mrr_p90_per_account": round(float(health_df["current_mrr_usd"].quantile(0.90)), 2),
            "paid_subs_total": int(len(paid_subs)),
            "trial_subs_total": int((subs_df["is_trial"]).sum()),
            "churned_paid_subs": int((paid_subs["churn_flag"]).sum()),
            "churn_events_total": int(len(churn_df)),
            "total_refunds_usd": round(float(churn_df["refund_amount_usd"].sum()), 2),
            "support_tickets_total": int(ticket_df["total_tickets"].sum()),
            "support_csat_rated_total": int(ticket_df["csat_rated_tickets"].sum()),
            "usage_events_total": int(usage_df["total_usage_events"].sum()),
            "usage_in_window_events": int(usage_df["in_window_events"].sum()),
            "usage_out_of_window_events": int(usage_df["out_of_window_events"].sum()),
        },
        "charts_generated": sorted([p.name for p in FIGURES_DIR.glob("eda_*.html")]),
    }

    EDA_SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("EDA summary and %d Altair charts generated.", len(summary["charts_generated"]))
    return summary


if __name__ == "__main__":
    res = run_eda_and_validation()
    print(json.dumps(res, indent=2))
