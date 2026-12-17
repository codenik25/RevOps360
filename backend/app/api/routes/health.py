"""Health check routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.config import get_logger, get_settings
from backend.app.core.database import get_db
from backend.app.repositories.analytics_repository import AnalyticsRepository
from backend.app.schemas.health import DatabaseHealthResponse, HealthStatusResponse

router = APIRouter(prefix="/health", tags=["Health"])
logger = get_logger("revops360.api.health")


@router.get("", response_model=HealthStatusResponse, summary="API Service Health")
def get_health() -> HealthStatusResponse:
    settings = get_settings()
    return HealthStatusResponse(
        status="ok",
        service=settings.app_name,
        version=settings.api_version,
        environment=settings.app_env,
        data_classification=settings.data_classification,
    )


@router.get("/database", response_model=DatabaseHealthResponse, summary="PostgreSQL Warehouse Connectivity Check")
def get_database_health(db: Session = Depends(get_db)) -> DatabaseHealthResponse:
    try:
        info = AnalyticsRepository.check_database_health(db)
        return DatabaseHealthResponse(
            status="ok",
            database_connected=True,
            database_name=info["database_name"],
            marts_view_count=info["marts_view_count"],
            marts_table_count=info["marts_table_count"],
        )
    except SQLAlchemyError:
        logger.exception("Database health check failed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "DATABASE_UNAVAILABLE", "message": "Analytics database is currently unreachable."},
        )
