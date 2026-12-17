"""Apply governed SQL views in database/views/*.sql to PostgreSQL."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import get_psycopg_connection, setup_logging

VIEWS_DIR = PROJECT_ROOT / "database" / "views"
logger = logging.getLogger("revops360.etl.views")


def apply_views(views_dir: Path = VIEWS_DIR) -> list[str]:
    """Execute ordered SQL view scripts (CREATE OR REPLACE VIEW) idempotently."""
    sql_files = sorted(views_dir.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"No SQL view files found in {views_dir}")

    applied: list[str] = []
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            for sql_file in sql_files:
                logger.info("Applying view script: %s", sql_file.name)
                cur.execute(sql_file.read_text(encoding="utf-8"))
                applied.append(sql_file.name)
        conn.commit()

    logger.info("Successfully applied %d SQL view scripts.", len(applied))
    return applied


if __name__ == "__main__":
    setup_logging()
    apply_views()
