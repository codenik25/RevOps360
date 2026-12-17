"""Operations routes (support tickets and feature usage)."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.dependencies import DateFilterParams, PaginationParams, date_filter_params, pagination_params
from backend.app.core.database import get_db
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.operations import FeatureUsageItem, SupportTicketItem
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/operations", tags=["Operations"])


@router.get("/support", response_model=PaginatedResponse[SupportTicketItem], summary="Support Ticket Volume, SLA & CSAT")
def get_operations_support(
    dates: DateFilterParams = Depends(date_filter_params),
    priority: Optional[Literal["urgent", "high", "medium", "low"]] = Query(default=None, description="Filter by ticket priority"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_support(db, dates.start_date, dates.end_date, priority, paging.page, paging.page_size)


@router.get("/feature-usage", response_model=PaginatedResponse[FeatureUsageItem], summary="Product Feature Usage & Error Rates")
def get_operations_feature_usage(
    is_beta: Optional[bool] = Query(default=None, description="Filter by beta feature status"),
    paging: PaginationParams = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    return AnalyticsService.get_paginated_feature_usage(db, is_beta, paging.page, paging.page_size)
