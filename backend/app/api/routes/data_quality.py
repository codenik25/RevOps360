"""Data quality and limitations routes."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.dependencies import PaginationParams, pagination_params
from backend.app.core.database import get_db
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.data_quality import DataQualityIssueItem, DataQualitySummaryResponse
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/data-quality", tags=["Data Quality"])


@router.get("/summary", response_model=DataQualitySummaryResponse, summary="Data Quality & Synthetic Limitations Summary")
def get_data_quality_summary(db: Session = Depends(get_db)):
    return AnalyticsService.get_data_quality_summary(db)


@router.get("/issues", response_model=PaginatedResponse[DataQualityIssueItem], summary="Documented Data Quality Issues Catalog")
def get_data_quality_issues(
    severity: Optional[Literal["critical", "high", "medium", "low", "info"]] = Query(default=None, description="Filter by issue severity"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_data_quality_issues(db, severity, paging.page, paging.page_size)
