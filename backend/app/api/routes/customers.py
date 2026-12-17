"""Customer summary, acquisition, segmentation, and health routes."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.dependencies import DateFilterParams, PaginationParams, date_filter_params, pagination_params
from backend.app.core.database import get_db
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.customers import (
    CustomerAcquisitionItem,
    CustomerHealthItem,
    CustomerSegmentItem,
    CustomerSummaryResponse,
)
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("/summary", response_model=CustomerSummaryResponse, summary="Customer Summary & Gross Revenue CLV")
def get_customers_summary(
    region: Optional[str] = Query(default=None, description="Filter summary metrics by country code"),
    channel: Optional[str] = Query(default=None, description="Filter summary metrics by acquisition channel"),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_customer_summary(db, region, channel)


@router.get("/acquisition", response_model=PaginatedResponse[CustomerAcquisitionItem], summary="Monthly Customer Signups & Trial Proxy")
def get_customers_acquisition(
    dates: DateFilterParams = Depends(date_filter_params),
    channel: Optional[str] = Query(default=None, description="Filter by acquisition channel"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_customer_acquisition(
        db, dates.start_date, dates.end_date, channel, paging.page, paging.page_size
    )


@router.get("/segments", response_model=PaginatedResponse[CustomerSegmentItem], summary="Customer Segmentation Rollup")
def get_customers_segments(
    plan: Optional[str] = Query(default=None, description="Filter by initial plan tier"),
    region: Optional[str] = Query(default=None, description="Filter by country code"),
    channel: Optional[str] = Query(default=None, description="Filter by acquisition channel"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_customer_segments(db, plan, region, channel, paging.page, paging.page_size)


@router.get("/health", response_model=PaginatedResponse[CustomerHealthItem], summary="Customer Health 360 & Heuristic Risk Index")
def get_customers_health(
    region: Optional[str] = Query(default=None, description="Filter by country code"),
    channel: Optional[str] = Query(default=None, description="Filter by acquisition channel"),
    risk_tier: Optional[Literal["High", "Medium", "Low"]] = Query(default=None, description="Filter by heuristic risk tier"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_customer_health(db, region, channel, risk_tier, paging.page, paging.page_size)
