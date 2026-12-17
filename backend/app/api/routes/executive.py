"""Executive KPI overview and trend routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.dependencies import DateFilterParams, date_filter_params
from backend.app.core.database import get_db
from backend.app.schemas.executive import ExecutiveOverviewResponse, ExecutiveTrendsResponse
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/executive", tags=["Executive"])


@router.get("/overview", response_model=ExecutiveOverviewResponse, summary="Executive KPI Scorecard")
def get_executive_overview(
    dates: DateFilterParams = Depends(date_filter_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_executive_overview(db, dates.start_date, dates.end_date)


@router.get("/trends", response_model=ExecutiveTrendsResponse, summary="Monthly Executive Trends & Exploratory Forecast")
def get_executive_trends(
    dates: DateFilterParams = Depends(date_filter_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_executive_trends(db, dates.start_date, dates.end_date)
