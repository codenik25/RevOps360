"""Automated verification tests for Day 5 Power BI PBIP/TMDL semantic model & reconciliation."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pandas as pd

from analytics.scripts.config import PROJECT_ROOT, get_psycopg_connection
from analytics.scripts.validate_powerbi_model import run_reconciliation

PBIP_DIR = PROJECT_ROOT / "powerbi" / "dashboards"
SM_DEF = PBIP_DIR / "RevOps360.SemanticModel" / "definition"
REP_DIR = PBIP_DIR / "RevOps360.Report"
DATASETS_DIR = PROJECT_ROOT / "powerbi" / "datasets"


def test_pbip_and_report_json_structure() -> None:
    """RevOps360.pbip, definition.pbism, definition.pbir, and 5-page report.json are valid."""
    pbip = json.loads((PBIP_DIR / "RevOps360.pbip").read_text(encoding="utf-8"))
    assert pbip["artifacts"][0]["report"]["path"] == "RevOps360.Report"

    pbism = json.loads((PBIP_DIR / "RevOps360.SemanticModel" / "definition.pbism").read_text(encoding="utf-8"))
    assert pbism["version"] == "1.0"

    pbir = json.loads((REP_DIR / "definition.pbir").read_text(encoding="utf-8"))
    assert pbir["datasetReference"]["byPath"]["path"] == "../RevOps360.SemanticModel"

    report = json.loads((REP_DIR / "report.json").read_text(encoding="utf-8"))
    pages = [s["displayName"] for s in report["sections"]]
    assert pages == [
        "Executive Overview",
        "Revenue Intelligence",
        "Customer Intelligence",
        "Product & Support Intelligence",
        "Data Quality & Limitations",
    ]
    for sec in report["sections"]:
        assert len(sec["visualContainers"]) >= 7
        for vc in sec["visualContainers"]:
            json.loads(vc["config"])


def test_tmdl_star_schema_no_ambiguous_active_paths() -> None:
    """TMDL semantic model enforces star schema, date table, and zero ambiguous active filter paths."""
    model_tmdl = (SM_DEF / "model.tmdl").read_text(encoding="utf-8")
    assert "discourageImplicitMeasures" in model_tmdl

    expected_tables = [
        "DimDate",
        "DimCustomer",
        "DimPlan",
        "DimChannel",
        "FactSubscriptionMonthly",
        "VwAccountMonthlyMRR",
        "FactSupportTicket",
        "FactFeatureUsageDaily",
        "FactChurnEvent",
        "VwCohortRetentionMatrix",
        "VwCustomerLifetimeValue",
        "VwCustomerHealth360",
    ]
    for tbl in expected_tables:
        assert f"ref table {tbl}" in model_tmdl
        assert (SM_DEF / "tables" / f"{tbl}.tmdl").exists()

    # Pending empty tables must NOT be imported into active BI model
    for forbidden in ["fact_invoice", "fact_campaign_daily", "fact_opportunity"]:
        assert forbidden not in model_tmdl.lower()

    dim_date_tmdl = (SM_DEF / "tables" / "DimDate.tmdl").read_text(encoding="utf-8")
    assert "dataCategory: Time" in dim_date_tmdl

    # Parse active relationships and verify no cycles or ambiguous multi-paths
    rel_text = (SM_DEF / "relationships.tmdl").read_text(encoding="utf-8")
    blocks = [b.strip() for b in rel_text.split("relationship ") if b.strip()]
    active_edges: list[tuple[str, str]] = []
    for blk in blocks:
        from_m = re.search(r"fromColumn:\s+(\w+)\.", blk)
        to_m = re.search(r"toColumn:\s+(\w+)\.", blk)
        is_inactive = "isActive: false" in blk
        if from_m and to_m and not is_inactive:
            active_edges.append((from_m.group(1), to_m.group(1)))

    # Neither DimCustomer->DimDate nor DimCustomer->DimPlan should be active (avoids ambiguity)
    assert ("DimCustomer", "DimDate") not in active_edges
    assert ("DimCustomer", "DimPlan") not in active_edges
    # FactSubscriptionMonthly->DimChannel must be inactive (routed cleanly via DimCustomer)
    assert ("FactSubscriptionMonthly", "DimChannel") not in active_edges
    assert ("DimCustomer", "DimChannel") in active_edges


def test_required_dax_measures_present_and_unsupported_kpis_absent() -> None:
    """All required DAX measures exist in TMDL & .dax library, and pending KPIs are not invented."""
    dax_file = (DATASETS_DIR / "revops360_dax_measures.dax").read_text(encoding="utf-8")
    all_tmdl = "\n".join(p.read_text(encoding="utf-8") for p in (SM_DEF / "tables").glob("*.tmdl"))

    required_measures = [
        "MRR",
        "ARR",
        "MoM MRR Growth %",
        "New MRR",
        "Expansion MRR",
        "Contraction MRR",
        "Churned MRR",
        "ARPC",
        "Revenue by Plan",
        "Revenue by Region",
        "Active Paying Customers",
        "New Customers",
        "Customer Retention %",
        "Account Logo Churn %",
        "Subscription Churn %",
        "Customer Acquisition Trend",
        "Gross Revenue CLV",
        "NRR %",
        "GRR %",
        "Cohort Retention %",
        "Support Ticket Volume",
        "Average Resolution Time",
        "Average Satisfaction Score",
        "Feature Usage Volume",
    ]
    for m in required_measures:
        assert f"measure '{m}'" in all_tmdl or f"measure {m} =" in all_tmdl, f"Missing TMDL measure: {m}"
        assert f"{m} =" in dax_file, f"Missing .dax measure: {m}"

    # Verify prohibited/pending KPIs are not defined as measures
    for prohibited in ["CAC =", "Campaign ROI =", "Opportunity Win Rate =", "Average Sales Cycle =", "Invoiced Revenue ="]:
        assert prohibited not in dax_file


def test_powerbi_dax_benchmarks_reconcile_to_postgresql() -> None:
    """Reconciliation script matches PostgreSQL 16 marts views to the penny."""
    summary = run_reconciliation()
    ref_df = pd.read_csv(DATASETS_DIR / "dax_reconciliation_reference.csv").set_index("dax_measure")

    assert ref_df.loc["MRR (2024-12)", "numeric_value"] == 10159608.0
    assert ref_df.loc["ARR (2024-12)", "numeric_value"] == 121915296.0
    assert ref_df.loc["MoM MRR Growth % (2024-12)", "numeric_value"] == 20.08
    assert ref_df.loc["Active Paying Customers (2024-12)", "numeric_value"] == 500.0
    assert ref_df.loc["NRR % (2024-12)", "numeric_value"] == 114.21
    assert ref_df.loc["GRR % (2024-12)", "numeric_value"] == 98.07
    assert ref_df.loc["Subscription Churn % (2024-12)", "numeric_value"] == 2.49
    assert ref_df.loc["Account Logo Churn % (2024-12)", "numeric_value"] == 0.0
    assert ref_df.loc["Support Ticket Volume (All Time)", "numeric_value"] == 2000.0
    assert ref_df.loc["Feature Usage Volume (All Time)", "numeric_value"] == 250525.0

    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT SUM(usage_count) FROM marts.fact_feature_usage_daily;")
            pg_usage_vol = float(cur.fetchone()[0])
    assert ref_df.loc["Feature Usage Volume (All Time)", "numeric_value"] == pg_usage_vol

    # Plan and Region sums must equal 2024-12 MRR exactly
    plan_sum = sum(float(r["mrr_usd"]) for r in summary["plan_mrr_2024_12"])
    reg_sum = sum(float(r["mrr_usd"]) for r in summary["region_mrr_2024_12"])
    assert plan_sum == 10159608.0
    assert reg_sum == 10159608.0
