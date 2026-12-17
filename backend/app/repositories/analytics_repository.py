"""Parameterized SQLAlchemy repository queries over PostgreSQL marts.* views & tables."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Convert SQLAlchemy Decimal values to float while preserving None."""
    out: dict[str, Any] = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            out[k] = float(v)
        else:
            out[k] = v
    return out


def _build_date_clauses(
    col: str,
    start_date: Optional[date],
    end_date: Optional[date],
    params: dict[str, Any],
    is_year_month: bool = False,
) -> list[str]:
    clauses: list[str] = []
    if start_date is not None:
        params["start_date"] = start_date
        if is_year_month:
            clauses.append(f"{col} >= TO_CHAR(CAST(:start_date AS DATE), 'YYYY-MM')")
        else:
            clauses.append(f"{col} >= :start_date")
    if end_date is not None:
        params["end_date"] = end_date
        if is_year_month:
            clauses.append(f"{col} <= TO_CHAR(CAST(:end_date AS DATE), 'YYYY-MM')")
        else:
            clauses.append(f"{col} <= :end_date")
    return clauses


def _run_paginated(
    db: Session,
    base_sql: str,
    order_sql: str,
    params: dict[str, Any],
    page: int,
    page_size: int,
) -> tuple[list[dict[str, Any]], int]:
    count_sql = text(f"SELECT COUNT(*) FROM ({base_sql}) AS sub;")
    total = int(db.execute(count_sql, params).scalar_one())

    paged_params = {**params, "limit": page_size, "offset": (page - 1) * page_size}
    data_sql = text(f"SELECT * FROM ({base_sql}) AS sub {order_sql} LIMIT :limit OFFSET :offset;")
    rows = [_normalize_row(dict(r)) for r in db.execute(data_sql, paged_params).mappings().all()]
    return rows, total


class AnalyticsRepository:
    """Data-access methods backed strictly by PostgreSQL marts.* views and tables."""

    @staticmethod
    def check_database_health(db: Session) -> dict[str, Any]:
        db_name = str(db.execute(text("SELECT current_database();")).scalar_one())
        view_cnt = int(
            db.execute(
                text("SELECT COUNT(*) FROM information_schema.views WHERE table_schema = 'marts';")
            ).scalar_one()
        )
        tbl_cnt = int(
            db.execute(
                text("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'marts' AND table_type = 'BASE TABLE';")
            ).scalar_one()
        )
        return {"database_name": db_name, "marts_view_count": view_cnt, "marts_table_count": tbl_cnt}

    @staticmethod
    def get_executive_kpis(
        db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        sql = text(f"SELECT * FROM marts.vw_executive_kpi_monthly {where_sql} ORDER BY snapshot_month_end;")
        return [_normalize_row(dict(r)) for r in db.execute(sql, params).mappings().all()]

    @staticmethod
    def get_mrr(
        db: Session,
        start_date: Optional[date],
        end_date: Optional[date],
        plan: Optional[str],
        region: Optional[str],
        channel: Optional[str],
        page: int,
        page_size: int,
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        if not any([plan, region, channel]):
            where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
            where_sql = f"WHERE {' AND '.join(where)}" if where else ""
            base_sql = f"""
                SELECT
                    snapshot_month_end, year_month, active_paying_accounts,
                    active_paid_subscriptions, active_trial_subscriptions,
                    active_paid_seats, mrr_usd, arr_usd, arpc_usd
                FROM marts.vw_mrr_monthly
                {where_sql}
            """
            return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

        where = _build_date_clauses("d.month_end_date", start_date, end_date, params)
        if plan:
            where.append("LOWER(p.plan_tier) = LOWER(:plan)")
            params["plan"] = plan
        if region:
            where.append("LOWER(c.country) = LOWER(:region)")
            params["region"] = region
        if channel:
            where.append("LOWER(ch.channel_code) = LOWER(:channel)")
            params["channel"] = channel
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""

        base_sql = f"""
            SELECT
                d.month_end_date AS snapshot_month_end,
                d.year_month,
                COUNT(DISTINCT f.customer_sk) FILTER (WHERE NOT f.is_trial AND f.is_active_at_month_end) AS active_paying_accounts,
                COUNT(*) FILTER (WHERE NOT f.is_trial AND f.is_active_at_month_end) AS active_paid_subscriptions,
                COUNT(*) FILTER (WHERE f.is_trial AND f.is_active_at_month_end) AS active_trial_subscriptions,
                SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.seats ELSE 0 END) AS active_paid_seats,
                SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.mrr_amount_usd ELSE 0 END)::NUMERIC(14, 2) AS mrr_usd,
                SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.arr_amount_usd ELSE 0 END)::NUMERIC(16, 2) AS arr_usd,
                ROUND(
                    SUM(CASE WHEN NOT f.is_trial AND f.is_active_at_month_end THEN f.mrr_amount_usd ELSE 0 END)
                    / NULLIF(COUNT(DISTINCT f.customer_sk) FILTER (WHERE NOT f.is_trial AND f.is_active_at_month_end), 0),
                    2
                ) AS arpc_usd
            FROM marts.fact_subscription_monthly f
            JOIN marts.dim_date d ON d.date_key = f.snapshot_month_key
            JOIN marts.dim_plan p ON p.plan_sk = f.plan_sk
            JOIN marts.dim_customer c ON c.customer_sk = f.customer_sk
            JOIN marts.dim_channel ch ON ch.channel_sk = c.channel_sk
            {where_sql}
            GROUP BY d.month_end_date, d.year_month
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

    @staticmethod
    def get_revenue_growth(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("g.snapshot_month_end", start_date, end_date, params)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"""
            SELECT
                g.snapshot_month_end, g.year_quarter, g.year_month,
                g.opening_mrr_usd, g.ending_mrr_usd, g.net_new_mrr_usd,
                g.mom_mrr_growth_pct, g.rolling_3m_avg_growth_pct,
                a.arr_usd, a.mom_net_new_arr_usd, a.qoq_arr_growth_pct, a.yoy_arr_growth_pct
            FROM marts.vw_revenue_growth_monthly g
            JOIN marts.vw_arr_trends a ON a.snapshot_month_key = g.snapshot_month_key
            {where_sql}
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

    @staticmethod
    def get_revenue_by_plan(
        db: Session, start_date: Optional[date], end_date: Optional[date], plan: Optional[str], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
        if plan:
            where.append("LOWER(plan_tier) = LOWER(:plan)")
            params["plan"] = plan
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"""
            SELECT
                snapshot_month_end, year_month, plan_tier, billing_frequency,
                active_paying_accounts, active_paid_subscriptions, active_trial_subscriptions,
                churned_paid_subscriptions, active_paid_seats, mrr_usd, arr_usd, mrr_share_pct
            FROM marts.vw_revenue_by_plan
            {where_sql}
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end DESC, mrr_usd DESC", params, page, page_size)

    @staticmethod
    def get_revenue_by_region(
        db: Session, start_date: Optional[date], end_date: Optional[date], region: Optional[str], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
        if region:
            where.append("LOWER(country) = LOWER(:region)")
            params["region"] = region
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"""
            SELECT
                snapshot_month_end, year_month, country,
                active_paying_accounts, active_paid_subscriptions, active_paid_seats,
                mrr_usd, arr_usd, arpc_usd, mrr_share_pct
            FROM marts.vw_revenue_by_region
            {where_sql}
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end DESC, mrr_usd DESC", params, page, page_size)

    @staticmethod
    def get_revenue_movements(
        db: Session,
        start_date: Optional[date],
        end_date: Optional[date],
        region: Optional[str],
        channel: Optional[str],
        page: int,
        page_size: int,
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        if not region and not channel:
            where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
            where_sql = f"WHERE {' AND '.join(where)}" if where else ""
            base_sql = f"""
                SELECT
                    snapshot_month_end, year_month, opening_mrr_usd, new_mrr_usd,
                    reactivated_mrr_usd, expansion_mrr_usd, contraction_mrr_usd,
                    account_churned_mrr_usd, cancelled_sub_mrr_usd, ending_mrr_usd, net_new_mrr_usd
                FROM marts.vw_expansion_contraction_monthly
                {where_sql}
            """
            return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

        where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
        if region:
            where.append("LOWER(country) = LOWER(:region)")
            params["region"] = region
        if channel:
            where.append("LOWER(channel_code) = LOWER(:channel)")
            params["channel"] = channel
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"""
            SELECT
                snapshot_month_end, year_month,
                SUM(opening_mrr_usd)::NUMERIC(14, 2) AS opening_mrr_usd,
                SUM(new_mrr_usd)::NUMERIC(14, 2) AS new_mrr_usd,
                SUM(reactivated_mrr_usd)::NUMERIC(14, 2) AS reactivated_mrr_usd,
                SUM(expansion_mrr_usd)::NUMERIC(14, 2) AS expansion_mrr_usd,
                SUM(contraction_mrr_usd)::NUMERIC(14, 2) AS contraction_mrr_usd,
                SUM(account_churned_mrr_usd)::NUMERIC(14, 2) AS account_churned_mrr_usd,
                SUM(cancelled_sub_mrr_usd)::NUMERIC(14, 2) AS cancelled_sub_mrr_usd,
                SUM(ending_mrr_usd)::NUMERIC(14, 2) AS ending_mrr_usd,
                (SUM(ending_mrr_usd) - SUM(opening_mrr_usd))::NUMERIC(14, 2) AS net_new_mrr_usd
            FROM marts.vw_account_monthly_mrr
            {where_sql}
            GROUP BY snapshot_month_end, year_month
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

    @staticmethod
    def get_customer_summary(
        db: Session, region: Optional[str], channel: Optional[str]
    ) -> dict[str, Any]:
        params: dict[str, Any] = {}
        where: list[str] = []
        if region:
            where.append("LOWER(country) = LOWER(:region)")
            params["region"] = region
        if channel:
            where.append("LOWER(channel_code) = LOWER(:channel)")
            params["channel"] = channel
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""

        agg = db.execute(
            text(
                f"""
                SELECT
                    COUNT(*) AS total_accounts,
                    COUNT(*) FILTER (WHERE current_mrr_usd > 0) AS active_paying_accounts,
                    COALESCE(SUM(current_mrr_usd), 0)::NUMERIC(14, 2) AS total_current_mrr_usd,
                    COALESCE(ROUND(AVG(current_mrr_usd), 2), 0) AS mean_mrr_per_account_usd,
                    COALESCE(ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY current_mrr_usd)::NUMERIC, 2), 0) AS median_mrr_per_account_usd,
                    COUNT(*) FILTER (WHERE has_churned_subscription_flag) AS accounts_with_churned_subscription,
                    COUNT(*) FILTER (WHERE has_churn_event_flag) AS accounts_with_churn_event,
                    COUNT(*) FILTER (WHERE dq_churn_indicator_conflict_flag) AS accounts_with_dq003_conflict
                FROM marts.vw_customer_health_360
                {where_sql};
                """
            ),
            params,
        ).mappings().one()

        clv_rows = [
            _normalize_row(dict(r))
            for r in db.execute(text("SELECT * FROM marts.vw_customer_lifetime_value;")).mappings().all()
        ]
        return {**_normalize_row(dict(agg)), "clv_segments": clv_rows}

    @staticmethod
    def get_customer_acquisition(
        db: Session, start_date: Optional[date], end_date: Optional[date], channel: Optional[str], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
        if channel:
            where.append("LOWER(channel_code) = LOWER(:channel)")
            params["channel"] = channel
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"""
            SELECT
                snapshot_month_end, year_month, channel_code, channel_group,
                total_signups, trial_signups, trial_signups_converted_to_paid,
                trial_to_paid_proxy_pct, new_paying_accounts, new_paid_mrr_usd
            FROM marts.vw_customer_acquisition_monthly
            {where_sql}
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end, channel_code", params, page, page_size)

    @staticmethod
    def get_customer_segments(
        db: Session, plan: Optional[str], region: Optional[str], channel: Optional[str], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where: list[str] = []
        if plan:
            where.append("LOWER(initial_plan_tier) = LOWER(:plan)")
            params["plan"] = plan
        if region:
            where.append("LOWER(country) = LOWER(:region)")
            params["region"] = region
        if channel:
            where.append("LOWER(channel_code) = LOWER(:channel)")
            params["channel"] = channel
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"SELECT * FROM marts.vw_customer_segmentation {where_sql}"
        return _run_paginated(db, base_sql, "ORDER BY total_current_mrr_usd DESC, industry, country", params, page, page_size)

    @staticmethod
    def get_customer_health(
        db: Session, region: Optional[str], channel: Optional[str]
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        where: list[str] = []
        if region:
            where.append("LOWER(country) = LOWER(:region)")
            params["region"] = region
        if channel:
            where.append("LOWER(channel_code) = LOWER(:channel)")
            params["channel"] = channel
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        sql = text(f"SELECT * FROM marts.vw_customer_health_360 {where_sql} ORDER BY current_mrr_usd DESC, account_id;")
        return [_normalize_row(dict(r)) for r in db.execute(sql, params).mappings().all()]

    @staticmethod
    def get_retention_overview(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("nrr.snapshot_month_end", start_date, end_date, params)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"""
            SELECT
                nrr.snapshot_month_end, nrr.year_quarter, nrr.year_month,
                nrr.opening_paying_accounts, ret.retained_opening_accounts,
                nrr.opening_mrr_usd, nrr.cohort_expansion_mrr_usd,
                nrr.cohort_contraction_mrr_usd, nrr.cohort_churned_mrr_usd,
                ret.customer_retention_rate_pct, ret.subscription_retention_rate_pct,
                nrr.nrr_pct, grr.grr_pct
            FROM marts.vw_net_revenue_retention_monthly nrr
            JOIN marts.vw_gross_revenue_retention_monthly grr
              ON grr.snapshot_month_key = nrr.snapshot_month_key
            JOIN marts.vw_customer_retention_monthly ret
              ON ret.snapshot_month_key = nrr.snapshot_month_key
            {where_sql}
        """
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

    @staticmethod
    def get_retention_cohorts(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("cohort_year_month", start_date, end_date, params, is_year_month=True)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"SELECT * FROM marts.vw_cohort_retention_matrix {where_sql}"
        return _run_paginated(
            db, base_sql, "ORDER BY cohort_year_month, months_since_first_paid", params, page, page_size
        )

    @staticmethod
    def get_churn_monthly(
        db: Session, start_date: Optional[date], end_date: Optional[date], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("snapshot_month_end", start_date, end_date, params)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"SELECT * FROM marts.vw_customer_churn_monthly {where_sql}"
        return _run_paginated(db, base_sql, "ORDER BY snapshot_month_end", params, page, page_size)

    @staticmethod
    def get_churn_reasons(db: Session) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT
                reason_code,
                COUNT(*) AS churn_event_count,
                COUNT(DISTINCT customer_sk) AS distinct_accounts,
                SUM(refund_amount_usd)::NUMERIC(12, 2) AS total_refund_usd,
                COUNT(*) FILTER (WHERE feedback_text IS NULL) AS missing_feedback_count
            FROM marts.fact_churn_event
            GROUP BY reason_code
            ORDER BY churn_event_count DESC;
            """
        )
        return [_normalize_row(dict(r)) for r in db.execute(sql).mappings().all()]

    @staticmethod
    def get_support_metrics(
        db: Session, start_date: Optional[date], end_date: Optional[date], priority: Optional[str], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where = _build_date_clauses("year_month", start_date, end_date, params, is_year_month=True)
        if priority:
            where.append("LOWER(priority) = LOWER(:priority)")
            params["priority"] = priority
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"SELECT * FROM marts.vw_support_ticket_analysis {where_sql}"
        return _run_paginated(db, base_sql, "ORDER BY year_month, priority", params, page, page_size)

    @staticmethod
    def get_feature_usage(
        db: Session, is_beta: Optional[bool], page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, Any] = {}
        where: list[str] = []
        if is_beta is not None:
            where.append("is_beta_feature = :is_beta")
            params["is_beta"] = is_beta
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_sql = f"SELECT * FROM marts.vw_feature_usage_analysis {where_sql}"
        return _run_paginated(db, base_sql, "ORDER BY total_usage_count DESC, feature_name", params, page, page_size)

    @staticmethod
    def get_dq_metrics(db: Session) -> dict[str, Any]:
        counts_sql = text(
            """
            SELECT
                (SELECT COUNT(*) FROM raw.ravenstack_accounts) AS raw_accounts,
                (SELECT COUNT(*) FROM raw.ravenstack_subscriptions) AS raw_subscriptions,
                (SELECT COUNT(*) FROM raw.ravenstack_churn_events) AS raw_churn_events,
                (SELECT COUNT(*) FROM raw.ravenstack_support_tickets) AS raw_support_tickets,
                (SELECT COUNT(*) FROM raw.ravenstack_feature_usage) AS raw_feature_usage,
                (SELECT COUNT(*) FROM marts.fact_subscription_monthly) AS mart_subscription_monthly,
                (SELECT COUNT(*) FROM staging.stg_feature_usage WHERE dq_duplicate_usage_id_flag) AS dq001_colliding_usage_id_rows,
                (SELECT COUNT(DISTINCT source_usage_id) FROM staging.stg_feature_usage) AS dq001_unique_source_usage_ids,
                (SELECT COUNT(*) FROM staging.stg_feature_usage WHERE NOT is_within_sub_window) AS dq002_out_of_window_usage_rows,
                (SELECT COUNT(*) FROM staging.stg_accounts WHERE dq_churn_indicator_conflict_flag) AS dq003_conflicting_churn_accounts,
                (SELECT COUNT(*) FROM staging.stg_subscriptions WHERE dq_conflicting_movement_flag) AS dq004_conflicting_upgrade_downgrade_subs,
                (SELECT COUNT(*) FROM marts.fact_support_ticket WHERE satisfaction_score IS NULL) AS dq005_null_csat_tickets,
                (SELECT COUNT(*) FROM marts.fact_churn_event WHERE feedback_text IS NULL) AS dq006_null_feedback_churn_events,
                (SELECT COUNT(*) FROM staging.stg_subscriptions WHERE NOT dq_pricing_valid_flag OR NOT dq_arr_valid_flag) AS dq007_invalid_pricing_or_arr_rows,
                (SELECT COUNT(*) FROM marts.fact_support_ticket t JOIN marts.dim_customer c ON c.customer_sk = t.customer_sk WHERE t.submitted_at < c.signup_date) AS dq008_tickets_before_signup;
            """
        )
        return _normalize_row(dict(db.execute(counts_sql).mappings().one()))
