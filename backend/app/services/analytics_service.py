"""Service layer coordinating repository queries, pagination metadata, and Day 4 artifacts."""

from __future__ import annotations

import json
import math
from datetime import date
from typing import Any, Optional

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.repositories.analytics_repository import AnalyticsRepository


def validate_date_range(start_date: Optional[date], end_date: Optional[date]) -> None:
    """Reject inverted date windows cleanly with HTTP 422."""
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_DATE_RANGE", "message": "start_date cannot be after end_date."},
        )


def _pagination_meta(page: int, page_size: int, total: int) -> dict[str, int]:
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {"page": page, "page_size": page_size, "total": total, "total_pages": total_pages}


class AnalyticsService:
    """Orchestrates governed analytics responses while enforcing KPI_DICTIONARY rules."""

    @staticmethod
    def get_executive_overview(
        db: Session, start_date: Optional[date], end_date: Optional[date]
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows = AnalyticsRepository.get_executive_kpis(db, start_date, end_date)
        latest = rows[-1] if rows else None
        totals = {
            "total_new_mrr_usd": round(sum(r["new_mrr_usd"] for r in rows), 2),
            "total_expansion_mrr_usd": round(sum(r["expansion_mrr_usd"] for r in rows), 2),
            "total_reactivated_mrr_usd": round(sum(r["reactivated_mrr_usd"] for r in rows), 2),
            "total_contraction_mrr_usd": round(sum(r["contraction_mrr_usd"] for r in rows), 2),
            "total_account_churned_mrr_usd": round(sum(r["account_churned_mrr_usd"] for r in rows), 2),
            "total_cancelled_sub_mrr_usd": round(sum(r["cancelled_sub_mrr_usd"] for r in rows), 2),
        }
        return {
            "as_of_month": latest["year_month"] if latest else None,
            "snapshot_kpis": latest,
            "period_totals": totals,
            "pending_kpis": [
                "Customer Acquisition Cost (CAC) — Pending SRC-008",
                "Campaign ROI — Pending SRC-008",
                "Sales Conversion Rate / Win Rate / Average Sales Cycle — Pending SRC-009",
                "Invoiced Revenue — Pending SRC-006",
            ],
            "data_classification": "synthetic",
            "disclaimer": (
                "Metrics derive from the synthetic RavenStack SaaS dataset (2023-01 to 2024-12). "
                "Trial subscriptions are excluded from MRR/ARR. Gross Margin % is TBD."
            ),
        }

    @staticmethod
    def get_executive_trends(
        db: Session, start_date: Optional[date], end_date: Optional[date]
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows = AnalyticsRepository.get_executive_kpis(db, start_date, end_date)
        fc_path = get_settings().project_root / "analytics" / "forecasting" / "forecast_results.json"
        forecast_items: list[dict] = []
        if fc_path.exists():
            fc_data = json.loads(fc_path.read_text(encoding="utf-8"))
            forecast_items = fc_data.get("three_month_forecast", [])
        return {
            "items": rows,
            "count": len(rows),
            "exploratory_forecast_note": (
                "Exploratory Holt_Linear_ES 3-month MRR projection on synthetic N=24 history; "
                "not business-grade financial accuracy."
            ),
            "three_month_exploratory_forecast": forecast_items,
            "data_classification": "synthetic",
        }

    @staticmethod
    def get_paginated_revenue_mrr(
        db: Session,
        start_date: Optional[date],
        end_date: Optional[date],
        plan: Optional[str],
        region: Optional[str],
        channel: Optional[str],
        page: int,
        page_size: int,
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_mrr(db, start_date, end_date, plan, region, channel, page, page_size)
        return {
            "items": rows,
            "pagination": _pagination_meta(page, page_size, total),
            "note": "Excludes trial subscriptions (is_trial = FALSE) and reflects month-end active recurring MRR.",
        }

    @staticmethod
    def get_paginated_revenue_growth(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_revenue_growth(db, start_date, end_date, page, page_size)
        return {"items": rows, "pagination": _pagination_meta(page, page_size, total)}

    @staticmethod
    def get_paginated_revenue_by_plan(
        db: Session, start_date: Optional[date], end_date: Optional[date], plan: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_revenue_by_plan(db, start_date, end_date, plan, page, page_size)
        return {
            "items": rows,
            "pagination": _pagination_meta(page, page_size, total),
            "note": "Trial subscriptions excluded from MRR/ARR; active_trial_subscriptions reported separately.",
        }

    @staticmethod
    def get_paginated_revenue_by_region(
        db: Session, start_date: Optional[date], end_date: Optional[date], region: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_revenue_by_region(db, start_date, end_date, region, page, page_size)
        return {"items": rows, "pagination": _pagination_meta(page, page_size, total)}

    @staticmethod
    def get_paginated_revenue_movements(
        db: Session,
        start_date: Optional[date],
        end_date: Optional[date],
        region: Optional[str],
        channel: Optional[str],
        page: int,
        page_size: int,
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_revenue_movements(db, start_date, end_date, region, channel, page, page_size)
        return {
            "items": rows,
            "pagination": _pagination_meta(page, page_size, total),
            "note": "Account-month MRR waterfall; cancelled_sub_mrr_usd shown separately from account_churned_mrr_usd.",
        }

    @staticmethod
    def get_customer_summary(
        db: Session, region: Optional[str], channel: Optional[str]
    ) -> dict[str, Any]:
        summary = AnalyticsRepository.get_customer_summary(db, region, channel)
        return {
            **summary,
            "clv_disclaimer": (
                "Gross Revenue CLV uses a 100% Gross Margin assumption (COGS/margin is TBD) and is NOT profit-based CLV. "
                "Segments with 0% strict account logo churn return null rather than fabricated denominators."
            ),
            "data_classification": "synthetic",
        }

    @staticmethod
    def get_paginated_customer_acquisition(
        db: Session, start_date: Optional[date], end_date: Optional[date], channel: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_customer_acquisition(db, start_date, end_date, channel, page, page_size)
        return {
            "items": rows,
            "pagination": _pagination_meta(page, page_size, total),
            "note": "CAC and Campaign ROI are pending SRC-008.",
        }

    @staticmethod
    def get_paginated_customer_segments(
        db: Session, plan: Optional[str], region: Optional[str], channel: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        rows, total = AnalyticsRepository.get_customer_segments(db, plan, region, channel, page, page_size)
        return {"items": rows, "pagination": _pagination_meta(page, page_size, total)}

    @staticmethod
    def get_paginated_customer_health(
        db: Session, region: Optional[str], channel: Optional[str], risk_tier: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        rows = AnalyticsRepository.get_customer_health(db, region, channel)
        risk_path = get_settings().project_root / "analytics" / "models" / "customer_risk_scores.csv"
        risk_map: dict[str, dict] = {}
        if risk_path.exists():
            rdf = pd.read_csv(risk_path)
            risk_map = {
                str(r["account_id"]): {
                    "heuristic_risk_score": float(r["heuristic_risk_score"]),
                    "risk_tier": str(r["risk_tier"]),
                    "top_risk_drivers": str(r["top_risk_drivers"]),
                }
                for _, r in rdf.iterrows()
            }

        enriched: list[dict[str, Any]] = []
        for r in rows:
            risk = risk_map.get(r["account_id"], {})
            merged = {
                **r,
                "heuristic_risk_score": risk.get("heuristic_risk_score"),
                "risk_tier": risk.get("risk_tier"),
                "top_risk_drivers": risk.get("top_risk_drivers"),
                "score_type": "heuristic_explainable_index",
                "is_calibrated_probability": False,
            }
            if risk_tier and (merged["risk_tier"] or "").lower() != risk_tier.lower():
                continue
            enriched.append(merged)

        total = len(enriched)
        start_idx = (page - 1) * page_size
        paged = enriched[start_idx : start_idx + page_size]
        return {
            "items": paged,
            "pagination": _pagination_meta(page, page_size, total),
            "note": (
                "heuristic_risk_score is an uncalibrated 0-100 operational triage index "
                "(is_calibrated_probability=false), NOT a validated churn probability."
            ),
        }

    @staticmethod
    def get_paginated_retention_overview(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_retention_overview(db, start_date, end_date, page, page_size)
        return {"items": rows, "pagination": _pagination_meta(page, page_size, total)}

    @staticmethod
    def get_paginated_retention_cohorts(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_retention_cohorts(db, start_date, end_date, page, page_size)
        return {"items": rows, "pagination": _pagination_meta(page, page_size, total)}

    @staticmethod
    def get_retention_churn(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_churn_monthly(db, start_date, end_date, page, page_size)
        reasons = AnalyticsRepository.get_churn_reasons(db)
        return {
            "monthly_churn": rows,
            "churn_reasons": reasons,
            "churn_definition_note": (
                "customer_churn_rate_pct measures opening-base accounts dropping to 0 active paid subscriptions; "
                "subscription_churn_rate_pct tracks individual subscription cancellations separately (DQ-003)."
            ),
            "pagination": _pagination_meta(page, page_size, total),
            "data_classification": "synthetic",
        }

    @staticmethod
    def get_paginated_support(
        db: Session, start_date: Optional[date], end_date: Optional[date], priority: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        validate_date_range(start_date, end_date)
        rows, total = AnalyticsRepository.get_support_metrics(db, start_date, end_date, priority, page, page_size)
        return {
            "items": rows,
            "pagination": _pagination_meta(page, page_size, total),
            "note": "NULL satisfaction_score preserved (58.75% rated coverage; observed scale 3-5). 1,077 tickets precede signup_date.",
        }

    @staticmethod
    def get_paginated_feature_usage(
        db: Session, is_beta: Optional[bool], page: int, page_size: int
    ) -> dict[str, Any]:
        rows, total = AnalyticsRepository.get_feature_usage(db, is_beta, page, page_size)
        return {
            "items": rows,
            "pagination": _pagination_meta(page, page_size, total),
            "note": "Preserves all 25,000 events (5,568 in-window + 19,432 out-of-window per DQ-002; 42 colliding usage_ids per DQ-001).",
        }

    @staticmethod
    def get_data_quality_summary(db: Session) -> dict[str, Any]:
        metrics = AnalyticsRepository.get_dq_metrics(db)
        gate_path = get_settings().project_root / "analytics" / "models" / "churn_validation_gate.json"
        gate_decision = "REJECT_SUPERVISED_CLASSIFIER"
        if gate_path.exists():
            gate_decision = json.loads(gate_path.read_text(encoding="utf-8")).get("gate_decision", gate_decision)

        return {
            "data_classification": "synthetic",
            "source_dataset": "RavenStack SaaS Subscription & Churn Dataset (MIT License)",
            "date_coverage": "2023-01-01 to 2024-12-31",
            "total_records_by_table": {
                "raw.ravenstack_accounts": metrics["raw_accounts"],
                "raw.ravenstack_subscriptions": metrics["raw_subscriptions"],
                "raw.ravenstack_churn_events": metrics["raw_churn_events"],
                "raw.ravenstack_support_tickets": metrics["raw_support_tickets"],
                "raw.ravenstack_feature_usage": metrics["raw_feature_usage"],
                "marts.fact_subscription_monthly": metrics["mart_subscription_monthly"],
            },
            "dq_metrics": {
                "dq001_colliding_usage_id_rows": metrics["dq001_colliding_usage_id_rows"],
                "dq001_unique_source_usage_ids": metrics["dq001_unique_source_usage_ids"],
                "dq002_out_of_window_usage_rows": metrics["dq002_out_of_window_usage_rows"],
                "dq003_conflicting_churn_accounts": metrics["dq003_conflicting_churn_accounts"],
                "dq004_conflicting_upgrade_downgrade_subs": metrics["dq004_conflicting_upgrade_downgrade_subs"],
                "dq005_null_csat_tickets": metrics["dq005_null_csat_tickets"],
                "dq006_null_feedback_churn_events": metrics["dq006_null_feedback_churn_events"],
                "dq007_invalid_pricing_or_arr_rows": metrics["dq007_invalid_pricing_or_arr_rows"],
                "dq008_tickets_before_signup": metrics["dq008_tickets_before_signup"],
            },
            "churn_modeling_gate": gate_decision,
            "pending_sources": [
                {"source_id": "SRC-006", "entity": "Invoices", "status": "Pending — Invoiced Revenue unavailable"},
                {"source_id": "SRC-008", "entity": "Marketing Campaigns & Spend", "status": "Pending — CAC & Campaign ROI unavailable"},
                {"source_id": "SRC-009", "entity": "Sales Opportunities", "status": "Pending — Win Rate, Sales Conversion & Cycle unavailable"},
            ],
            "limitations_summary": [
                "All records originate from a synthetic SaaS dataset; do not interpret as real company financials.",
                "Supervised churn classification is blocked; customer health uses an uncalibrated 0-100 heuristic risk index.",
                "Gross Margin % is TBD; CLV reflects Gross Revenue CLV (100% margin assumption).",
            ],
        }

    @staticmethod
    def get_data_quality_issues(
        db: Session, severity: Optional[str], page: int, page_size: int
    ) -> dict[str, Any]:
        m = AnalyticsRepository.get_dq_metrics(db)
        catalog = [
            {
                "issue_id": "DQ-001",
                "severity": "high",
                "affected_table": "staging.stg_feature_usage / marts.fact_feature_usage_daily",
                "affected_count": m["dq001_colliding_usage_id_rows"],
                "description": "21 duplicate source usage_id values (42 rows) caused by 6-hex ID collisions.",
                "remediation": "Assigned IDENTITY surrogate key usage_sk and flagged collisions.",
                "status": "mitigated_preserved",
            },
            {
                "issue_id": "DQ-002",
                "severity": "critical",
                "affected_table": "marts.fact_feature_usage_daily",
                "affected_count": m["dq002_out_of_window_usage_rows"],
                "description": "Feature usage timestamps fall outside subscription [start_date, end_date].",
                "remediation": "Preserved all 25,000 events and annotated is_within_sub_window.",
                "status": "flagged_preserved",
            },
            {
                "issue_id": "DQ-003",
                "severity": "critical",
                "affected_table": "marts.dim_customer",
                "affected_count": m["dq003_conflicting_churn_accounts"],
                "description": "accounts.churn_flag, subscriptions.churn_flag, and churn_events conflict across 400/500 accounts.",
                "remediation": "Separated Account Logo Churn from Subscription Churn; preserved raw flags.",
                "status": "flagged_reconciled",
            },
            {
                "issue_id": "DQ-004",
                "severity": "medium",
                "affected_table": "marts.fact_subscription_monthly",
                "affected_count": m["dq004_conflicting_upgrade_downgrade_subs"],
                "description": "23 subscriptions carry both upgrade_flag=TRUE and downgrade_flag=TRUE.",
                "remediation": "Flagged dq_conflicting_movement_flag and computed MRR movements from monthly deltas.",
                "status": "mitigated_flagged",
            },
            {
                "issue_id": "DQ-005",
                "severity": "medium",
                "affected_table": "marts.fact_support_ticket",
                "affected_count": m["dq005_null_csat_tickets"],
                "description": "41.25% of support tickets lack satisfaction_score; observed scores span 3-5 only.",
                "remediation": "Preserved SQL NULLs without imputation; reported csat_response_rate_pct.",
                "status": "preserved_documented",
            },
            {
                "issue_id": "DQ-006",
                "severity": "low",
                "affected_table": "marts.fact_churn_event",
                "affected_count": m["dq006_null_feedback_churn_events"],
                "description": "24.67% of churn events lack qualitative feedback_text.",
                "remediation": "Preserved SQL NULLs and relied on structured reason_code.",
                "status": "preserved_documented",
            },
            {
                "issue_id": "DQ-007",
                "severity": "info",
                "affected_table": "staging.stg_subscriptions",
                "affected_count": m["dq007_invalid_pricing_or_arr_rows"],
                "description": "Pricing integrity check (MRR = seats * tier_price; ARR = MRR * 12; trial MRR = 0).",
                "remediation": "100% verified (0 invalid rows).",
                "status": "verified_pass",
            },
            {
                "issue_id": "DQ-008",
                "severity": "high",
                "affected_table": "marts.fact_support_ticket",
                "affected_count": m["dq008_tickets_before_signup"],
                "description": "53.85% of support tickets have submitted_at preceding account.signup_date.",
                "remediation": "Blocked supervised churn modeling via Day 4 validation gate.",
                "status": "documented_blocker",
            },
        ]

        if severity:
            catalog = [c for c in catalog if c["severity"].lower() == severity.lower()]

        total = len(catalog)
        start_idx = (page - 1) * page_size
        return {
            "items": catalog[start_idx : start_idx + page_size],
            "pagination": _pagination_meta(page, page_size, total),
        }
