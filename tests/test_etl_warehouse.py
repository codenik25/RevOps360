"""Automated Pytest verification suite for RevOps360 PostgreSQL warehouse & ETL."""

from __future__ import annotations

import pandas as pd
import pytest

from analytics.scripts.config import RAW_DATA_DIR, get_psycopg_connection
from analytics.scripts.run_pipeline import collect_dq_summary, run_pipeline


def _fetch_one(sql: str):
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchone()[0]


def _fetch_all(sql: str):
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


@pytest.mark.parametrize(
    "raw_table,csv_name,expected_rows",
    [
        ("raw.ravenstack_accounts", "ravenstack_accounts.csv", 500),
        ("raw.ravenstack_subscriptions", "ravenstack_subscriptions.csv", 5000),
        ("raw.ravenstack_churn_events", "ravenstack_churn_events.csv", 600),
        ("raw.ravenstack_support_tickets", "ravenstack_support_tickets.csv", 2000),
        ("raw.ravenstack_feature_usage", "ravenstack_feature_usage.csv", 25000),
    ],
)
def test_source_csv_to_raw_row_counts(raw_table: str, csv_name: str, expected_rows: int) -> None:
    """Source CSV row counts must match raw table row counts 1:1."""
    csv_rows = len(pd.read_csv(RAW_DATA_DIR / csv_name, dtype=str, keep_default_na=False))
    db_rows = _fetch_one(f"SELECT COUNT(*) FROM {raw_table};")
    assert csv_rows == expected_rows
    assert db_rows == csv_rows


def test_staging_and_mart_row_counts() -> None:
    """All staging and populated mart tables preserve expected source record counts."""
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_accounts;") == 500
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_subscriptions;") == 5000
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_churn_events;") == 600
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_support_tickets;") == 2000
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_feature_usage;") == 25000

    assert _fetch_one("SELECT COUNT(*) FROM marts.dim_customer;") == 500
    assert _fetch_one("SELECT COUNT(*) FROM marts.dim_channel;") == 5
    assert _fetch_one("SELECT COUNT(*) FROM marts.dim_date;") == 1461
    assert _fetch_one("SELECT COUNT(*) FROM marts.fact_support_ticket;") == 2000
    assert _fetch_one("SELECT COUNT(*) FROM marts.fact_churn_event;") == 600
    assert _fetch_one("SELECT COUNT(*) FROM marts.fact_feature_usage_daily;") == 25000
    assert _fetch_one("SELECT COUNT(*) FROM marts.fact_subscription_monthly;") == _fetch_one(
        "SELECT COUNT(*) FROM staging.stg_subscription_monthly;"
    )


def test_referential_integrity_in_marts() -> None:
    """Every fact foreign key must resolve cleanly to its dimension table."""
    checks = [
        """
        SELECT COUNT(*) FROM marts.fact_subscription_monthly f
        LEFT JOIN marts.dim_customer c ON f.customer_sk = c.customer_sk
        LEFT JOIN marts.dim_plan p ON f.plan_sk = p.plan_sk
        LEFT JOIN marts.dim_date d ON f.snapshot_month_key = d.date_key
        LEFT JOIN marts.dim_channel ch ON f.channel_sk = ch.channel_sk
        WHERE c.customer_sk IS NULL OR p.plan_sk IS NULL OR d.date_key IS NULL OR ch.channel_sk IS NULL;
        """,
        """
        SELECT COUNT(*) FROM marts.fact_support_ticket f
        LEFT JOIN marts.dim_customer c ON f.customer_sk = c.customer_sk
        LEFT JOIN marts.dim_date d1 ON f.submitted_date_key = d1.date_key
        LEFT JOIN marts.dim_date d2 ON f.closed_date_key = d2.date_key
        WHERE c.customer_sk IS NULL OR d1.date_key IS NULL OR d2.date_key IS NULL;
        """,
        """
        SELECT COUNT(*) FROM marts.fact_churn_event f
        LEFT JOIN marts.dim_customer c ON f.customer_sk = c.customer_sk
        LEFT JOIN marts.dim_date d ON f.churn_date_key = d.date_key
        WHERE c.customer_sk IS NULL OR d.date_key IS NULL;
        """,
        """
        SELECT COUNT(*) FROM marts.fact_feature_usage_daily f
        LEFT JOIN marts.dim_customer c ON f.customer_sk = c.customer_sk
        LEFT JOIN marts.dim_plan p ON f.plan_sk = p.plan_sk
        LEFT JOIN marts.dim_date d ON f.usage_date_key = d.date_key
        WHERE c.customer_sk IS NULL OR p.plan_sk IS NULL OR d.date_key IS NULL;
        """,
    ]
    for sql in checks:
        assert _fetch_one(sql) == 0


def test_dq001_duplicate_usage_id_handling() -> None:
    """DQ-001: All 25,000 usage events preserved with unique surrogate usage_sk and collision flags."""
    dq = collect_dq_summary()
    assert dq["dq001_total_usage_rows"] == 25000
    assert dq["dq001_unique_source_usage_ids"] == 24979
    assert dq["dq001_flagged_collision_rows"] == 42
    assert _fetch_one("SELECT COUNT(DISTINCT usage_sk) FROM marts.fact_feature_usage_daily;") == 25000


def test_dq002_out_of_window_usage_preserved_and_flagged() -> None:
    """DQ-002: Out-of-window telemetry is preserved (never deleted) and accurately flagged."""
    dq = collect_dq_summary()
    assert dq["dq002_in_window_usage_rows"] == 5568
    assert dq["dq002_before_start_usage_rows"] == 19142
    assert dq["dq002_after_end_usage_rows"] == 290
    assert (
        dq["dq002_in_window_usage_rows"]
        + dq["dq002_before_start_usage_rows"]
        + dq["dq002_after_end_usage_rows"]
    ) == 25000


def test_dq003_churn_indicators_preserved_and_reconciled() -> None:
    """DQ-003: Conflicting account, subscription, and churn-event indicators are preserved & flagged."""
    dq = collect_dq_summary()
    assert dq["dq003_raw_account_churn_true"] == 110
    assert dq["dq003_has_churned_sub_accounts"] == 312
    assert dq["dq003_has_churn_event_accounts"] == 352
    assert dq["dq003_conflicting_churn_accounts"] == 400


def test_dq004_simultaneous_upgrade_downgrade_flagged() -> None:
    """DQ-004: 23 subscriptions with both upgrade_flag and downgrade_flag are flagged."""
    dq = collect_dq_summary()
    assert dq["dq004_conflicting_upgrade_downgrade"] == 23
    assert _fetch_one(
        "SELECT COUNT(DISTINCT subscription_id) FROM marts.fact_subscription_monthly WHERE dq_conflicting_movement_flag;"
    ) == 23


def test_dq005_and_dq006_null_preservation() -> None:
    """DQ-005 & DQ-006: Missing satisfaction_score and feedback_text must stay SQL NULL."""
    dq = collect_dq_summary()
    assert dq["dq005_null_satisfaction_scores"] == 825
    assert dq["dq006_null_churn_feedback"] == 148
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_subscriptions WHERE end_date IS NULL;") == 4514


def test_dq007_pricing_and_arr_integrity() -> None:
    """DQ-007: Non-trial MRR = seats * unit_price, trial MRR = 0, and ARR = MRR * 12."""
    dq = collect_dq_summary()
    assert dq["dq007_invalid_pricing_rows"] == 0
    assert dq["dq007_invalid_arr_rows"] == 0
    assert _fetch_one(
        "SELECT COUNT(*) FROM staging.stg_subscriptions WHERE is_trial AND mrr_amount_usd <> 0;"
    ) == 0


def test_date_and_numeric_conversions() -> None:
    """Staging and mart columns use strong PostgreSQL date/numeric types and valid bounds."""
    col_types = dict(
        _fetch_all(
            """
            SELECT table_name || '.' || column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'staging'
              AND table_name IN ('stg_subscriptions', 'stg_support_tickets', 'stg_churn_events');
            """
        )
    )
    assert col_types["stg_subscriptions.start_date"] == "date"
    assert col_types["stg_subscriptions.mrr_amount_usd"] == "numeric"
    assert col_types["stg_support_tickets.closed_at"] == "timestamp without time zone"
    assert col_types["stg_support_tickets.satisfaction_score"] == "smallint"
    assert col_types["stg_churn_events.refund_amount_usd"] == "numeric"

    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_subscriptions WHERE end_date < start_date;") == 0
    assert _fetch_one("SELECT COUNT(*) FROM staging.stg_support_tickets WHERE closed_at::DATE < submitted_at;") == 0


def test_pipeline_idempotency() -> None:
    """Re-running the complete ETL pipeline produces identical counts and skips applied migrations."""
    before_counts = {
        tbl: _fetch_one(f"SELECT COUNT(*) FROM {tbl};")
        for tbl in [
            "raw.ravenstack_accounts",
            "raw.ravenstack_subscriptions",
            "raw.ravenstack_feature_usage",
            "staging.stg_subscription_monthly",
            "staging.stg_feature_usage",
            "marts.dim_customer",
            "marts.fact_subscription_monthly",
            "marts.fact_feature_usage_daily",
        ]
    }
    result = run_pipeline(skip_migrations=False)
    assert result["migrations"]["newly_applied"] == []
    assert len(result["migrations"]["skipped_existing"]) == 5

    after_counts = {tbl: _fetch_one(f"SELECT COUNT(*) FROM {tbl};") for tbl in before_counts}
    assert after_counts == before_counts
