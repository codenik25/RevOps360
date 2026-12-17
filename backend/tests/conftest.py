"""Pytest fixtures for RevOps360 FastAPI backend."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.main import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    """FastAPI TestClient backed by live PostgreSQL 16 revops360 warehouse."""
    with TestClient(app) as c:
        yield c
