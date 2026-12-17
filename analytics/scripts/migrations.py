"""Repeatable SQL migration runner with schema_migrations tracking for RevOps360."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from analytics.scripts.config import MIGRATIONS_DIR, get_psycopg_connection

logger = logging.getLogger("revops360.etl.migrations")

EXPECTED_MIGRATION_OBJECTS: dict[str, tuple[str, list[str]]] = {
    "001_create_schemas.sql": ("schema", ["raw", "staging", "marts"]),
    "002_create_raw_tables.sql": (
        "table",
        [
            "raw.ravenstack_accounts",
            "raw.ravenstack_subscriptions",
            "raw.ravenstack_churn_events",
            "raw.ravenstack_support_tickets",
            "raw.ravenstack_feature_usage",
        ],
    ),
    "003_create_staging_tables.sql": (
        "table",
        [
            "staging.stg_accounts",
            "staging.stg_subscriptions",
            "staging.stg_subscription_monthly",
            "staging.stg_churn_events",
            "staging.stg_support_tickets",
            "staging.stg_feature_usage",
        ],
    ),
    "004_create_mart_tables.sql": (
        "table",
        [
            "marts.dim_date",
            "marts.dim_channel",
            "marts.dim_plan",
            "marts.dim_customer",
            "marts.fact_subscription_monthly",
            "marts.fact_support_ticket",
            "marts.fact_churn_event",
            "marts.fact_feature_usage_daily",
            "marts.fact_invoice",
            "marts.fact_campaign_daily",
            "marts.fact_opportunity",
        ],
    ),
    "005_create_indexes.sql": (
        "index",
        [
            "staging.idx_stg_subs_account",
            "staging.idx_stg_sub_month_cust",
            "staging.idx_stg_usage_sub",
            "staging.idx_stg_usage_src_id",
            "staging.idx_stg_tickets_acct",
            "staging.idx_stg_churn_acct",
            "marts.idx_dim_date_ym",
            "marts.idx_dim_cust_signup",
            "marts.idx_fsm_month_cust",
            "marts.idx_fsm_plan_active",
            "marts.idx_fst_cust_date",
            "marts.idx_fce_cust_date",
            "marts.idx_ffu_cust_date",
            "marts.idx_ffu_sub",
        ],
    ),
}


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _objects_exist(cur, kind: str, names: list[str]) -> bool:
    if kind == "schema":
        cur.execute(
            "SELECT schema_name FROM information_schema.schemata WHERE schema_name = ANY(%s);",
            (names,),
        )
        found = {r[0] for r in cur.fetchall()}
        return all(n in found for n in names)

    if kind == "table":
        cur.execute(
            """
            SELECT table_schema || '.' || table_name
            FROM information_schema.tables
            WHERE table_schema IN ('raw', 'staging', 'marts');
            """
        )
        found = {r[0] for r in cur.fetchall()}
        return all(n in found for n in names)

    if kind == "index":
        cur.execute(
            """
            SELECT schemaname || '.' || indexname
            FROM pg_indexes
            WHERE schemaname IN ('raw', 'staging', 'marts');
            """
        )
        found = {r[0] for r in cur.fetchall()}
        return all(n in found for n in names)

    return False


def get_applied_migrations() -> dict[str, str]:
    """Return mapping of applied migration filenames to SHA-256 checksums."""
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT to_regclass('public.schema_migrations') IS NOT NULL;
                """
            )
            if not cur.fetchone()[0]:
                return {}
            cur.execute("SELECT filename, checksum FROM public.schema_migrations ORDER BY filename;")
            return {row[0]: row[1] for row in cur.fetchall()}


def run_migrations(migrations_dir: Path = MIGRATIONS_DIR) -> dict[str, list[str]]:
    """Inspect existing DB objects/tracking table and apply only pending SQL migrations."""
    sql_files = sorted(migrations_dir.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"No SQL migration files found in {migrations_dir}")

    applied_newly: list[str] = []
    skipped_existing: list[str] = []

    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS public.schema_migrations (
                    filename    VARCHAR(255) PRIMARY KEY,
                    checksum    VARCHAR(64) NOT NULL,
                    applied_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
            cur.execute("SELECT filename, checksum FROM public.schema_migrations;")
            recorded = {row[0]: row[1] for row in cur.fetchall()}

            for sql_file in sql_files:
                checksum = _file_sha256(sql_file)
                if sql_file.name in recorded:
                    skipped_existing.append(sql_file.name)
                    logger.info("Migration already recorded, skipping: %s", sql_file.name)
                    continue

                spec = EXPECTED_MIGRATION_OBJECTS.get(sql_file.name)
                if spec and _objects_exist(cur, spec[0], spec[1]):
                    cur.execute(
                        """
                        INSERT INTO public.schema_migrations (filename, checksum)
                        VALUES (%s, %s)
                        ON CONFLICT (filename) DO NOTHING;
                        """,
                        (sql_file.name, checksum),
                    )
                    skipped_existing.append(sql_file.name)
                    logger.info(
                        "All objects for %s already exist in database; recorded without re-executing.",
                        sql_file.name,
                    )
                    continue

                logger.info("Applying pending migration: %s", sql_file.name)
                cur.execute(sql_file.read_text(encoding="utf-8"))
                cur.execute(
                    """
                    INSERT INTO public.schema_migrations (filename, checksum)
                    VALUES (%s, %s);
                    """,
                    (sql_file.name, checksum),
                )
                applied_newly.append(sql_file.name)

        conn.commit()

    logger.info(
        "Migration check complete. Newly applied: %d, Skipped existing: %d",
        len(applied_newly),
        len(skipped_existing),
    )
    return {"newly_applied": applied_newly, "skipped_existing": skipped_existing}
