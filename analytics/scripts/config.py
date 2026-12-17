"""Configuration, logging, and PostgreSQL connection helpers for RevOps360 ETL."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import psycopg
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
MIGRATIONS_DIR = PROJECT_ROOT / "database" / "migrations"


def setup_logging(level: Optional[str] = None) -> logging.Logger:
    """Configure structured console logging for the ETL pipeline."""
    log_level = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
    return logging.getLogger("revops360.etl")


def load_db_settings() -> dict[str, str]:
    """Load PostgreSQL connection parameters from .env / environment variables."""
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)

    required = ["POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"]
    settings: dict[str, str] = {}
    missing: list[str] = []
    for key in required:
        val = os.getenv(key)
        if not val:
            missing.append(key)
        else:
            settings[key] = val

    if missing:
        raise RuntimeError(f"Missing required database environment variables: {', '.join(missing)}")
    return settings


def get_sqlalchemy_engine() -> Engine:
    """Create a SQLAlchemy engine using URL.create to safely handle special characters."""
    cfg = load_db_settings()
    url = URL.create(
        drivername="postgresql+psycopg",
        username=cfg["POSTGRES_USER"],
        password=cfg["POSTGRES_PASSWORD"],
        host=cfg["POSTGRES_HOST"],
        port=int(cfg["POSTGRES_PORT"]),
        database=cfg["POSTGRES_DB"],
    )
    return create_engine(url, future=True)


def get_psycopg_connection() -> psycopg.Connection:
    """Open a psycopg v3 connection using explicit keyword arguments."""
    cfg = load_db_settings()
    return psycopg.connect(
        host=cfg["POSTGRES_HOST"],
        port=int(cfg["POSTGRES_PORT"]),
        dbname=cfg["POSTGRES_DB"],
        user=cfg["POSTGRES_USER"],
        password=cfg["POSTGRES_PASSWORD"],
    )
