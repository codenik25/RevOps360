"""Health endpoint response schemas."""

from __future__ import annotations

from pydantic import BaseModel


class HealthStatusResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    data_classification: str


class DatabaseHealthResponse(BaseModel):
    status: str
    database_connected: bool
    database_name: str
    marts_view_count: int
    marts_table_count: int
