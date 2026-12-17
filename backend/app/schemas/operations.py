"""Operations (support & feature usage) and Data Quality schemas."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel


class SupportTicketItem(BaseModel):
    year_month: str
    priority: str
    total_tickets: int
    distinct_accounts: int
    escalated_tickets: int
    escalation_rate_pct: Optional[float] = None
    avg_first_response_minutes: Optional[float] = None
    avg_resolution_hours: Optional[float] = None
    csat_rated_tickets: int
    csat_response_rate_pct: Optional[float] = None
    avg_satisfaction_score: Optional[float] = None


class FeatureUsageItem(BaseModel):
    feature_name: str
    is_beta_feature: bool
    total_usage_events: int
    in_window_events: int
    out_of_window_events: int
    dq001_colliding_usage_id_rows: int
    distinct_accounts: int
    distinct_subscriptions: int
    total_usage_count: int
    avg_usage_count_per_event: Optional[float] = None
    total_usage_hours: Optional[float] = None
    total_error_count: int
    error_rate_per_100_uses: Optional[float] = None


class DataQualitySummaryResponse(BaseModel):
    data_classification: str = "synthetic"
    source_dataset: str
    date_coverage: str
    total_records_by_table: dict[str, int]
    dq_metrics: dict[str, int]
    churn_modeling_gate: str
    pending_sources: list[dict[str, str]]
    limitations_summary: list[str]


class DataQualityIssueItem(BaseModel):
    issue_id: str
    severity: str
    affected_table: str
    affected_count: int
    description: str
    remediation: str
    status: str
