"""Retention, cohort, and churn schemas."""

from __future__ import annotations

from datetime import date
from typing import Optional
from pydantic import BaseModel


class RetentionOverviewItem(BaseModel):
    snapshot_month_end: date
    year_quarter: str
    year_month: str
    opening_paying_accounts: int
    retained_opening_accounts: int
    opening_mrr_usd: float
    cohort_expansion_mrr_usd: float
    cohort_contraction_mrr_usd: float
    cohort_churned_mrr_usd: float
    customer_retention_rate_pct: Optional[float] = None
    subscription_retention_rate_pct: Optional[float] = None
    nrr_pct: Optional[float] = None
    grr_pct: Optional[float] = None


class CohortRetentionItem(BaseModel):
    cohort_year_month: str
    months_since_first_paid: int
    activity_year_month: str
    cohort_paying_accounts: int
    retained_paying_accounts: int
    logo_retention_pct: Optional[float] = None
    cohort_initial_mrr_usd: float
    cohort_mrr_usd: float
    cohort_nrr_pct: Optional[float] = None


class ChurnMonthlyItem(BaseModel):
    snapshot_month_end: date
    year_month: str
    opening_paying_accounts: int
    churned_paying_accounts: int
    customer_churn_rate_pct: Optional[float] = None
    opening_accounts_with_sub_churn: int
    opening_paid_subscriptions: int
    churned_from_opening_paid_subs: int
    total_churned_paid_subs: int
    subscription_churn_rate_pct: Optional[float] = None
    churn_events_logged: int
    accounts_with_churn_event: int
    refund_amount_usd: float


class ChurnReasonSummary(BaseModel):
    reason_code: str
    churn_event_count: int
    distinct_accounts: int
    total_refund_usd: float
    missing_feedback_count: int


class ChurnResponse(BaseModel):
    monthly_churn: list[ChurnMonthlyItem]
    churn_reasons: list[ChurnReasonSummary]
    churn_definition_note: str
    pagination: dict
    data_classification: str = "synthetic"
