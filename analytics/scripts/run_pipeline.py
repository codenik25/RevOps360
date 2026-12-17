"""End-to-end ETL pipeline entrypoint and data-quality metrics summary."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Ensure project root is on sys.path when executed as `python analytics/scripts/run_pipeline.py`
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import get_psycopg_connection, setup_logging
from analytics.scripts.extract_raw import ingest_raw_tables
from analytics.scripts.load_marts import load_mart_tables
from analytics.scripts.migrations import run_migrations
from analytics.scripts.transform_staging import transform_staging_tables

logger = logging.getLogger("revops360.etl.runner")


def collect_dq_summary() -> dict[str, int]:
    """Query PostgreSQL staging & marts tables to summarize all 7 DQ checks."""
    queries = {
        "dq001_total_usage_rows": "SELECT COUNT(*) FROM staging.stg_feature_usage;",
        "dq001_unique_source_usage_ids": "SELECT COUNT(DISTINCT source_usage_id) FROM staging.stg_feature_usage;",
        "dq001_flagged_collision_rows": "SELECT COUNT(*) FROM staging.stg_feature_usage WHERE dq_duplicate_usage_id_flag;",
        "dq002_in_window_usage_rows": "SELECT COUNT(*) FROM staging.stg_feature_usage WHERE is_within_sub_window;",
        "dq002_before_start_usage_rows": "SELECT COUNT(*) FROM staging.stg_feature_usage WHERE dq_usage_window_status = 'before_start';",
        "dq002_after_end_usage_rows": "SELECT COUNT(*) FROM staging.stg_feature_usage WHERE dq_usage_window_status = 'after_end';",
        "dq003_raw_account_churn_true": "SELECT COUNT(*) FROM staging.stg_accounts WHERE raw_account_churn_flag;",
        "dq003_has_churned_sub_accounts": "SELECT COUNT(*) FROM staging.stg_accounts WHERE has_churned_subscription_flag;",
        "dq003_has_churn_event_accounts": "SELECT COUNT(*) FROM staging.stg_accounts WHERE has_churn_event_flag;",
        "dq003_conflicting_churn_accounts": "SELECT COUNT(*) FROM staging.stg_accounts WHERE dq_churn_indicator_conflict_flag;",
        "dq004_conflicting_upgrade_downgrade": "SELECT COUNT(*) FROM staging.stg_subscriptions WHERE dq_conflicting_movement_flag;",
        "dq005_null_satisfaction_scores": "SELECT COUNT(*) FROM marts.fact_support_ticket WHERE satisfaction_score IS NULL;",
        "dq006_null_churn_feedback": "SELECT COUNT(*) FROM marts.fact_churn_event WHERE feedback_text IS NULL;",
        "dq007_invalid_pricing_rows": "SELECT COUNT(*) FROM staging.stg_subscriptions WHERE NOT dq_pricing_valid_flag;",
        "dq007_invalid_arr_rows": "SELECT COUNT(*) FROM staging.stg_subscriptions WHERE NOT dq_arr_valid_flag;",
    }
    results: dict[str, int] = {}
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            for key, sql in queries.items():
                cur.execute(sql)
                results[key] = int(cur.fetchone()[0])
    return results


def run_pipeline(skip_migrations: bool = False) -> dict:
    """Execute migrations (unless skipped), raw ingestion, staging transforms, mart loads, and DQ audit."""
    setup_logging()
    logger.info("Starting RevOps360 Day 2 ETL pipeline...")
    migrations = {"skipped": True} if skip_migrations else run_migrations()
    raw_counts = ingest_raw_tables()
    staging_counts = transform_staging_tables()
    mart_counts = load_mart_tables()
    dq_metrics = collect_dq_summary()
    logger.info("RevOps360 Day 2 ETL pipeline completed successfully.")
    return {
        "migrations": migrations,
        "raw_counts": raw_counts,
        "staging_counts": staging_counts,
        "mart_counts": mart_counts,
        "dq_metrics": dq_metrics,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RevOps360 ETL pipeline.")
    parser.add_argument(
        "--skip-migrations",
        action="store_true",
        help="Resume directly from raw CSV ingestion without running migrations.",
    )
    args = parser.parse_args()
    summary = run_pipeline(skip_migrations=args.skip_migrations)
    for section, data in summary.items():
        logger.info("%s -> %s", section, data)
