"""Revenue domain schemas."""

from __future__ import annotations

from datetime import date
from typing import Optional
from pydantic import BaseModel


class MrrPoint(BaseModel):
    snapshot_month_end: date
    year_month: str
    active_paying_accounts: int
    active_paid_subscriptions: int
    active_trial_subscriptions: int
    active_paid_seats: int
    mrr_usd: float
    arr_usd: float
    arpc_usd: Optional[float] = None


class RevenueGrowthPoint(BaseModel):
    snapshot_month_end: date
    year_quarter: str
    year_month: str
    opening_mrr_usd: Optional[float] = None
    ending_mrr_usd: float
    net_new_mrr_usd: float
    mom_mrr_growth_pct: Optional[float] = None
    rolling_3m_avg_growth_pct: Optional[float] = None
    arr_usd: float
    mom_net_new_arr_usd: float
    qoq_arr_growth_pct: Optional[float] = None
    yoy_arr_growth_pct: Optional[float] = None


class PlanRevenueItem(BaseModel):
    snapshot_month_end: date
    year_month: str
    plan_tier: str
    billing_frequency: str
    active_paying_accounts: int
    active_paid_subscriptions: int
    active_trial_subscriptions: int
    churned_paid_subscriptions: int
    active_paid_seats: int
    mrr_usd: float
    arr_usd: float
    mrr_share_pct: Optional[float] = None


class RegionRevenueItem(BaseModel):
    snapshot_month_end: date
    year_month: str
    country: str
    active_paying_accounts: int
    active_paid_subscriptions: int
    active_paid_seats: int
    mrr_usd: float
    arr_usd: float
    arpc_usd: Optional[float] = None
    mrr_share_pct: Optional[float] = None


class RevenueMovementItem(BaseModel):
    snapshot_month_end: date
    year_month: str
    opening_mrr_usd: float
    new_mrr_usd: float
    reactivated_mrr_usd: float
    expansion_mrr_usd: float
    contraction_mrr_usd: float
    account_churned_mrr_usd: float
    cancelled_sub_mrr_usd: float
    ending_mrr_usd: float
    net_new_mrr_usd: float
