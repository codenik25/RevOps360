"""Shared query parameter dependencies for FastAPI routes."""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import Query
from pydantic import BaseModel


class PaginationParams(BaseModel):
    page: int
    page_size: int


def pagination_params(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=50, ge=1, le=200, description="Items per page (1-200)"),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


class DateFilterParams(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None


def date_filter_params(
    start_date: Optional[date] = Query(default=None, description="Inclusive start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(default=None, description="Inclusive end date (YYYY-MM-DD)"),
) -> DateFilterParams:
    return DateFilterParams(start_date=start_date, end_date=end_date)
