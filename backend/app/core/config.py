"""Application configuration reusing repository database environment loaders."""

from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analytics.scripts.config import load_db_settings  # noqa: E402


class Settings(BaseModel):
    """Runtime API settings loaded strictly from environment variables."""

    app_name: str = "RevOps360 Analytics API"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    api_version: str = "1.0.0"
    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    data_classification: str = "synthetic"
    project_root: Path = PROJECT_ROOT


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load non-secret API settings from .env / environment."""
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)

    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
    origins = [o.strip() for o in raw_origins.split(",") if o.strip()]
    return Settings(
        app_name=os.getenv("APP_NAME", "RevOps360 Analytics API"),
        app_env=os.getenv("APP_ENV", "development"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        cors_origins=origins or ["http://localhost:5173"],
    )


def get_logger(name: str = "revops360.api") -> logging.Logger:
    """Return a structured logger without exposing credentials."""
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    return logging.getLogger(name)


__all__ = ["Settings", "get_settings", "get_logger", "load_db_settings", "PROJECT_ROOT"]
