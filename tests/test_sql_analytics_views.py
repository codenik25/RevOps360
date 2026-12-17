"""Automated SQL reconciliation & KPI governance tests for Day 3 views and queries."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import re

import pytest

from analytics.scripts.config import PROJECT_ROOT, get_psycopg_connection

EXPECTED_VIEWS = [
    "vw_account_monthly_mrr",
    "vw_arr_trends",
    "vw_cohort_retention_matrix",
    "vw_customer_acquisition_monthly",
    "vw_customer_churn_monthly",
    "vw_customer_health_360",
    "vw_customer_lifetime_value",
    "vw_customer_retention_monthly",
    "vw_customer_segmentation",
    "vw_executive_kpi_monthly",
    "vw_expansion_contraction_monthly",
    "vw_feature_usage_analysis",
    "vw_gross_revenue_retention_monthly",
    "vw_mrr_monthly",
    "vw_net_revenue_retention_monthly",
    "vw_revenue_by_plan",
    "vw_revenue_by_region",
    "vw_revenue_growth_monthly",
    "vw_support_ticket_analysis",
]


def _query_all(sql: str) -> list[tuple]:
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def _query_one(sql: str):
    return _query_all(sql)[0][0]


def test_all_expected_views_exist() -> None:
    """All 19 governed analytical views exist in the marts schema."""
    found = {
        r[0]
        for r in _query_all(
            "SELECT table_name FROM information_schema.views WHERE table_schema = 'marts';"
        )
    }
    for view_name in EXPECTED_VIEWS:
        assert view_name in found, f"Missing view marts.{view_name}"


def test_no_duplicate_customers_and_grain_integrity() -> None:
    """Account-month, Customer-360, and subscription-month views maintain strict grain."""
    assert _query_one("SELECT COUNT(*) FROM marts.vw_customer_health_360;") == 500
    assert _query_one("SELECT COUNT(DISTINCT customer_sk) FROM marts.vw_customer_health_360;") == 500

    # vw_account_monthly_mrr: 500 customers * 24 months = 12,000 rows
    assert _query_one("SELECT COUNT(*) FROM marts.vw_account_monthly_mrr;") == 12000
    bad_months = _query_all(
        """
        SELECT year_month, COUNT(*), COUNT(DISTINCT customer_sk)
        FROM marts.vw_account_monthly_mrr
        GROUP BY year_month
        HAVING COUNT(*) <> 500 OR COUNT(DISTINCT customer_sk) <> 500;
        """
    )
    assert bad_months == []

    # fact_subscription_monthly grain uniqueness
    assert _query_one(
        """
        SELECT COUNT(*) - COUNT(DISTINCT (subscription_id, snapshot_month_key))
        FROM marts.fact_subscription_monthly;
        """
    ) == 0


def test_date_boundaries_across_monthly_views() -> None:
    """Monthly KPI views span exactly 24 months from 2023-01 to 2024-12."""
    for view_name in [
        "vw_mrr_monthly",
        "vw_arr_trends",
        "vw_revenue_growth_monthly",
        "vw_expansion_contraction_monthly",
        "vw_customer_churn_monthly",
        "vw_customer_retention_monthly",
        "vw_net_revenue_retention_monthly",
        "vw_gross_revenue_retention_monthly",
        "vw_executive_kpi_monthly",
    ]:
        cnt, min_ym, max_ym = _query_all(
            f"SELECT COUNT(*), MIN(year_month), MAX(year_month) FROM marts.{view_name};"
        )[0]
        assert cnt == 24, f"{view_name} expected 24 months, got {cnt}"
        assert min_ym == "2023-01"
        assert max_ym == "2024-12"


def test_revenue_reconciliation_across_views_and_facts() -> None:
    """MRR reconciles identically across fact_subscription_monthly, plan, region, and customer 360."""
    mismatches_fact = _query_all(
        """
        WITH raw_fact AS (
            SELECT
                snapshot_month_key,
                SUM(CASE WHEN NOT is_trial AND is_active_at_month_end THEN mrr_amount_usd ELSE 0 END)::NUMERIC(14,2) AS fact_mrr
            FROM marts.fact_subscription_monthly
            GROUP BY snapshot_month_key
        )
        SELECT v.year_month, v.mrr_usd, f.fact_mrr
        FROM marts.vw_mrr_monthly v
        JOIN raw_fact f ON f.snapshot_month_key = v.snapshot_month_key
        WHERE v.mrr_usd <> f.fact_mrr;
        """
    )
    assert mismatches_fact == []

    mismatches_plan = _query_all(
        """
        WITH plan_sum AS (
            SELECT snapshot_month_key, SUM(mrr_usd)::NUMERIC(14,2) AS plan_mrr
            FROM marts.vw_revenue_by_plan
            GROUP BY snapshot_month_key
        )
        SELECT v.year_month, v.mrr_usd, p.plan_mrr
        FROM marts.vw_mrr_monthly v
        JOIN plan_sum p ON p.snapshot_month_key = v.snapshot_month_key
        WHERE v.mrr_usd <> p.plan_mrr;
        """
    )
    assert mismatches_plan == []

    mismatches_region = _query_all(
        """
        WITH reg_sum AS (
            SELECT snapshot_month_key, SUM(mrr_usd)::NUMERIC(14,2) AS reg_mrr
            FROM marts.vw_revenue_by_region
            GROUP BY snapshot_month_key
        )
        SELECT v.year_month, v.mrr_usd, r.reg_mrr
        FROM marts.vw_mrr_monthly v
        JOIN reg_sum r ON r.snapshot_month_key = v.snapshot_month_key
        WHERE v.mrr_usd <> r.reg_mrr;
        """
    )
    assert mismatches_region == []

    # Latest month MRR in vw_mrr_monthly equals sum of current_mrr_usd in vw_customer_health_360
    latest_mrr = _query_one(
        "SELECT mrr_usd FROM marts.vw_mrr_monthly ORDER BY snapshot_month_end DESC LIMIT 1;"
    )
    health_mrr = _query_one("SELECT SUM(current_mrr_usd) FROM marts.vw_customer_health_360;")
    assert latest_mrr == health_mrr


def test_mrr_waterfall_identity_and_arr_arpc_formulas() -> None:
    """Waterfall algebra, ARR = MRR * 12, and ARPC = MRR / active_paying_accounts hold exactly."""
    bad_waterfall = _query_all(
        """
        SELECT year_month,
               opening_mrr_usd + new_mrr_usd + reactivated_mrr_usd + expansion_mrr_usd
               - contraction_mrr_usd - account_churned_mrr_usd AS expected_ending,
               ending_mrr_usd
        FROM marts.vw_expansion_contraction_monthly
        WHERE (opening_mrr_usd + new_mrr_usd + reactivated_mrr_usd + expansion_mrr_usd
               - contraction_mrr_usd - account_churned_mrr_usd) <> ending_mrr_usd;
        """
    )
    assert bad_waterfall == []

    bad_arr = _query_all(
        "SELECT year_month FROM marts.vw_mrr_monthly WHERE arr_usd <> mrr_usd * 12;"
    )
    assert bad_arr == []

    bad_arpc = _query_all(
        """
        SELECT year_month
        FROM marts.vw_mrr_monthly
        WHERE arpc_usd <> ROUND(mrr_usd / NULLIF(active_paying_accounts, 0), 2);
        """
    )
    assert bad_arpc == []


def test_retention_churn_nrr_grr_kpi_consistency() -> None:
    """Retention + Churn = 100%, GRR <= 100%, GRR <= NRR, and M+0 cohort = 100%."""
    rows = _query_all(
        """
        SELECT year_month, opening_paying_accounts, customer_churn_rate_pct,
               customer_retention_rate_pct, nrr_pct, grr_pct
        FROM marts.vw_executive_kpi_monthly
        ORDER BY snapshot_month_end;
        """
    )
    for ym, open_accts, churn_pct, ret_pct, nrr_pct, grr_pct in rows:
        if ym == "2023-01":
            assert open_accts == 0
            assert churn_pct is None
            assert ret_pct is None
            assert nrr_pct is None
            assert grr_pct is None
        else:
            assert open_accts > 0
            assert churn_pct + ret_pct == Decimal("100.00")
            assert Decimal("0.00") <= grr_pct <= Decimal("100.00")
            assert grr_pct <= nrr_pct

    # M+0 cohort retention and NRR must equal 100.00%
    bad_m0 = _query_all(
        """
        SELECT cohort_year_month, logo_retention_pct, cohort_nrr_pct
        FROM marts.vw_cohort_retention_matrix
        WHERE months_since_first_paid = 0
          AND (logo_retention_pct <> 100.00 OR cohort_nrr_pct <> 100.00);
        """
    )
    assert bad_m0 == []


def test_null_handling_and_dq_preservation_in_views() -> None:
    """NULLs in CSAT, churn feedback, and zero-churn CLV are preserved without fabrication."""
    # Support view preserves all 2,000 tickets and 1,175 rated CSAT scores (825 NULLs excluded)
    total_t, total_rated = _query_all(
        "SELECT SUM(total_tickets), SUM(csat_rated_tickets) FROM marts.vw_support_ticket_analysis;"
    )[0]
    assert total_t == 2000
    assert total_rated == 1175

    # Feature usage view preserves all 25,000 events (5,568 in-window + 19,432 out-of-window)
    tot_u, in_w, out_w = _query_all(
        """
        SELECT SUM(total_usage_events), SUM(in_window_events), SUM(out_of_window_events)
        FROM marts.vw_feature_usage_analysis;
        """
    )[0]
    assert tot_u == 25000
    assert in_w == 5568
    assert out_w == 19432

    # Zero-churn segments in CLV must yield NULL for logo CLV rather than fabricating a number
    bad_clv = _query_all(
        """
        SELECT segment_type, segment_value
        FROM marts.vw_customer_lifetime_value
        WHERE avg_monthly_logo_churn_pct = 0 AND gross_revenue_clv_logo_usd IS NOT NULL;
        """
    )
    assert bad_clv == []


def test_all_22_analytical_queries_execute_cleanly() -> None:
    """Every query Q01-Q22 in analytical_queries.sql runs cleanly and returns rows."""
    sql_path = Path(PROJECT_ROOT) / "analytics" / "scripts" / "analytical_queries.sql"
    sql_text = sql_path.read_text(encoding="utf-8")
    blocks = re.split(r"(?=-- \[Q\d+\])", sql_text)
    queries = [b.strip() for b in blocks if b.strip().startswith("-- [Q")]
    assert len(queries) == 22

    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            for block in queries:
                header = block.splitlines()[0]
                cur.execute(block)
                rows = cur.fetchall()
                assert len(rows) > 0, f"Query returned 0 rows: {header}"
