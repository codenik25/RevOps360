"""Raw layer CSV ingestion into PostgreSQL raw.* tables."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from analytics.scripts.config import RAW_DATA_DIR, get_psycopg_connection

logger = logging.getLogger("revops360.etl.extract_raw")

RAW_TABLE_FILES: dict[str, str] = {
    "raw.ravenstack_accounts": "ravenstack_accounts.csv",
    "raw.ravenstack_subscriptions": "ravenstack_subscriptions.csv",
    "raw.ravenstack_churn_events": "ravenstack_churn_events.csv",
    "raw.ravenstack_support_tickets": "ravenstack_support_tickets.csv",
    "raw.ravenstack_feature_usage": "ravenstack_feature_usage.csv",
}


def copy_rows(cur, table_name: str, columns: list[str], rows: list[tuple]) -> None:
    """Bulk-load rows into PostgreSQL using psycopg COPY protocol."""
    col_sql = ", ".join(columns)
    with cur.copy(f"COPY {table_name} ({col_sql}) FROM STDIN") as copy:
        for row in rows:
            copy.write_row(row)


def ingest_raw_tables(raw_dir: Path = RAW_DATA_DIR) -> dict[str, int]:
    """Load all raw CSV files losslessly into raw.* tables (idempotent truncate+reload)."""
    ingested_counts: dict[str, int] = {}

    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            for table_name, filename in RAW_TABLE_FILES.items():
                csv_path = raw_dir / filename
                if not csv_path.exists():
                    raise FileNotFoundError(f"Missing raw CSV file: {csv_path}")

                df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
                df["_source_row_num"] = range(1, len(df) + 1)
                df["_source_file"] = filename

                columns = list(df.columns)
                rows = list(df.itertuples(index=False, name=None))

                cur.execute(f"TRUNCATE TABLE {table_name};")
                copy_rows(cur, table_name, columns, rows)

                ingested_counts[table_name] = len(rows)
                logger.info("Loaded %d rows into %s from %s", len(rows), table_name, filename)

        conn.commit()

    return ingested_counts
