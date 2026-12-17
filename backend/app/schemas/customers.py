"""Customer summary, acquisition, segmentation, CLV, and health schemas."""

from __future__ import annotations

from datetime import date
from typing import Optional
from pydantic import BaseModel


class ClvSegmentItem(BaseModel):
    segment_type: str
    segment_value: str
    latest_paying_accounts: int
    latest_mrr_usd: float
    latest_arpc_usd: Optional[float] = None
    avg_monthly_logo_churn_pct: Optional[float] = None
    gross_revenue_clv_logo_usd: Optional[float] = None
    avg_monthly_sub_churn_pct: Optional[float] = None
    sub_churn_implied_clv_usd: Optional[float] = None
    avg_realized_cumulative_mrr_usd: Optional[float] = None


class CustomerSummaryResponse(BaseModel):
    total_accounts: int
    active_paying_accounts: int
    total_current_mrr_usd: float
    mean_mrr_per_account_usd: float
    median_mrr_per_account_usd: float
    accounts_with_churned_subscription: int
    accounts_with_churn_event: int
    accounts_with_dq003_conflict: int
    clv_segments: list[ClvSegmentItem]
    clv_disclaimer: str
    data_classification: str = "synthetic"


class CustomerAcquisitionItem(BaseModel):
    snapshot_month_end: date
    year_month: str
    channel_code: str
    channel_group: str
    total_signups: int
    trial_signups: int
    trial_signups_converted_to_paid: int
    trial_to_paid_proxy_pct: Optional[float] = None
    new_paying_accounts: int
    new_paid_mrr_usd: float


class CustomerSegmentItem(BaseModel):
    industry: str
    country: str
    initial_plan_tier: str
    channel_code: str
    total_accounts: int
    active_paying_accounts: int
    total_active_paid_seats: int
    total_current_mrr_usd: float
    arpc_usd: Optional[float] = None
    raw_account_churn_flagged: int
    accounts_with_churned_sub: int
    accounts_with_churn_event: int


class CustomerHealthItem(BaseModel):
    customer_sk: int
    account_id: str
    account_name: str
    industry: str
    country: str
    signup_date: date
    channel_code: str
    current_mrr_usd: float
    current_arr_usd: float
    current_active_paid_subs: int
    lifetime_subscriptions: int
    lifetime_churned_paid_subs: int
    raw_account_churn_flag: bool
    has_churned_subscription_flag: bool
    has_churn_event_flag: bool
    dq_churn_indicator_conflict_flag: bool
    total_tickets: int
    escalated_tickets: int
    avg_resolution_hours: Optional[float] = None
    avg_satisfaction_score: Optional[float] = None
    distinct_features_used: int
    total_usage_count: int
    total_error_count: int
    heuristic_risk_score: Optional[float] = None
    risk_tier: Optional[str] = None
    top_risk_drivers: Optional[str] = None
    score_type: str = "heuristic_explainable_index"
    is_calibrated_probability: bool = False
