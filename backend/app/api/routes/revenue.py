"""Revenue intelligence routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.dependencies import DateFilterParams, PaginationParams, date_filter_params, pagination_params
from backend.app.core.database import get_db
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.revenue import (
    MrrPoint,
    PlanRevenueItem,
    RegionRevenueItem,
    RevenueGrowthPoint,
    RevenueMovementItem,
)
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/revenue", tags=["Revenue"])


@router.get("/mrr", response_model=PaginatedResponse[MrrPoint], summary="Monthly Recurring Revenue (MRR & ARR)")
def get_revenue_mrr(
    dates: DateFilterParams = Depends(date_filter_params),
    plan: Optional[str] = Query(default=None, description="Filter by plan tier (Basic, Pro, Enterprise)"),
    region: Optional[str] = Query(default=None, description="Filter by country code (e.g., US, UK, IN)"),
    channel: Optional[str] = Query(default=None, description="Filter by acquisition channel (organic, ads, event, partner, other)"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_revenue_mrr(
        db, dates.start_date, dates.end_date, plan, region, channel, paging.page, paging.page_size
    )


@router.get("/growth", response_model=PaginatedResponse[RevenueGrowthPoint], summary="MoM MRR & ARR Growth Rates")
def get_revenue_growth(
    dates: DateFilterParams = Depends(date_filter_params),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_revenue_growth(db, dates.start_date, dates.end_date, paging.page, paging.page_size)


@router.get("/by-plan", response_model=PaginatedResponse[PlanRevenueItem], summary="Recurring Revenue by Plan Tier & Billing Frequency")
def get_revenue_by_plan(
    dates: DateFilterParams = Depends(date_filter_params),
    plan: Optional[str] = Query(default=None, description="Filter by plan tier (Basic, Pro, Enterprise)"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_revenue_by_plan(db, dates.start_date, dates.end_date, plan, paging.page, paging.page_size)


@router.get("/by-region", response_model=PaginatedResponse[RegionRevenueItem], summary="Recurring Revenue & ARPC by Country")
def get_revenue_by_region(
    dates: DateFilterParams = Depends(date_filter_params),
    region: Optional[str] = Query(default=None, description="Filter by country code"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_revenue_by_region(db, dates.start_date, dates.end_date, region, paging.page, paging.page_size)


@router.get("/movements", response_model=PaginatedResponse[RevenueMovementItem], summary="Monthly MRR Waterfall Movements")
def get_revenue_movements(
    dates: DateFilterParams = Depends(date_filter_params),
    region: Optional[str] = Query(default=None, description="Filter by country code"),
    channel: Optional[str] = Query(default=None, description="Filter by acquisition channel"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_revenue_movements(
        db, dates.start_date, dates.end_date, region, channel, paging.page, paging.page_size
    )
