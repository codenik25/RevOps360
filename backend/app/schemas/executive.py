"""Executive KPI overview and trend schemas."""

from __future__ import annotations

from datetime import date
from typing import Optional
from pydantic import BaseModel


class ExecutiveTrendPoint(BaseModel):
    snapshot_month_end: date
    year_quarter: str
    year_month: str
    active_paying_accounts: int
    active_paid_subscriptions: int
    active_trial_subscriptions: int
    mrr_usd: float
    arr_usd: float
    arpc_usd: Optional[float] = None
    net_new_mrr_usd: float
    mom_mrr_growth_pct: Optional[float] = None
    new_mrr_usd: float
    expansion_mrr_usd: float
    reactivated_mrr_usd: float
    contraction_mrr_usd: float
    account_churned_mrr_usd: float
    cancelled_sub_mrr_usd: float
    opening_paying_accounts: int
    churned_paying_accounts: int
    customer_churn_rate_pct: Optional[float] = None
    customer_retention_rate_pct: Optional[float] = None
    subscription_churn_rate_pct: Optional[float] = None
    nrr_pct: Optional[float] = None
    grr_pct: Optional[float] = None


class ExecutiveOverviewResponse(BaseModel):
    as_of_month: Optional[str] = None
    snapshot_kpis: Optional[ExecutiveTrendPoint] = None
    period_totals: dict[str, float]
    pending_kpis: list[str]
    data_classification: str = "synthetic"
    disclaimer: str


class ExecutiveTrendsResponse(BaseModel):
    items: list[ExecutiveTrendPoint]
    count: int
    exploratory_forecast_note: str
    three_month_exploratory_forecast: list[dict]
    data_classification: str = "synthetic"
