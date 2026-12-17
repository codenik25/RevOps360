"""Retention, cohorts, and churn routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.dependencies import DateFilterParams, PaginationParams, date_filter_params, pagination_params
from backend.app.core.database import get_db
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.retention import ChurnResponse, CohortRetentionItem, RetentionOverviewItem
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/retention", tags=["Retention"])


@router.get("/overview", response_model=PaginatedResponse[RetentionOverviewItem], summary="NRR, GRR & Customer Retention Overview")
def get_retention_overview(
    dates: DateFilterParams = Depends(date_filter_params),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_retention_overview(db, dates.start_date, dates.end_date, paging.page, paging.page_size)


@router.get("/cohorts", response_model=PaginatedResponse[CohortRetentionItem], summary="Monthly Cohort Retention & Net Dollar Retention Matrix")
def get_retention_cohorts(
    dates: DateFilterParams = Depends(date_filter_params),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_retention_cohorts(db, dates.start_date, dates.end_date, paging.page, paging.page_size)


@router.get("/churn", response_model=ChurnResponse, summary="Account Logo Churn vs. Subscription Churn & Reasons")
def get_retention_churn(
    dates: DateFilterParams = Depends(date_filter_params),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_retention_churn(db, dates.start_date, dates.end_date, paging.page, paging.page_size)
