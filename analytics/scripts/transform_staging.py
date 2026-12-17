"""Staging transformations: type casting, normalization, DQ flags, and monthly spine."""

from __future__ import annotations

import logging
from datetime import date

import pandas as pd

from analytics.scripts.config import get_psycopg_connection, get_sqlalchemy_engine
from analytics.scripts.extract_raw import copy_rows

logger = logging.getLogger("revops360.etl.transform_staging")

PLAN_UNIT_PRICES: dict[str, float] = {
    "Basic": 19.0,
    "Pro": 49.0,
    "Enterprise": 199.0,
}

# Dataset coverage end boundary observed in raw CSVs (2023-01-01 to 2024-12-31)
SPINE_MAX_MONTH_START = pd.Timestamp("2024-12-01")


def _parse_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().map({"true": True, "false": False})


def _clean_nullable_text(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.strip()
    return cleaned.where(cleaned != "", None)


def _parse_int(series: pd.Series) -> pd.Series:
    """Parse integer strings (including exact '.0' float strings) without silent truncation."""
    nums = series.astype(str).str.strip().astype(float)
    if not nums.apply(float.is_integer).all():
        raise ValueError("Non-integer fractional value encountered in integer column.")
    return nums.astype(int)


def _parse_nullable_int(series: pd.Series) -> list[int | None]:
    """Parse nullable integer strings preserving missing values as Python None."""
    out: list[int | None] = []
    for val in _clean_nullable_text(series):
        if val is None:
            out.append(None)
        else:
            fval = float(val)
            if not fval.is_integer():
                raise ValueError(f"Non-integer fractional value {val!r} in nullable integer column.")
            out.append(int(fval))
    return out


def _to_python_records(df: pd.DataFrame, columns: list[str]) -> list[tuple]:
    """Convert DataFrame columns to tuples with Python None for missing values."""
    records: list[tuple] = []
    for row in df[columns].itertuples(index=False, name=None):
        cleaned = []
        for col, v in zip(columns, row):
            if pd.isna(v):
                cleaned.append(None)
            elif col == "satisfaction_score":
                cleaned.append(int(v))
            else:
                cleaned.append(v)
        records.append(tuple(cleaned))
    return records


def _build_subscription_monthly(stg_subs: pd.DataFrame) -> pd.DataFrame:
    """Expand each subscription across calendar months from start_date to end_date/max_month."""
    rows: list[dict] = []
    for sub in stg_subs.itertuples(index=False):
        start_m = pd.Timestamp(sub.start_date).to_period("M").to_timestamp()
        end_m = (
            pd.Timestamp(sub.end_date).to_period("M").to_timestamp()
            if sub.end_date is not None and not pd.isna(sub.end_date)
            else SPINE_MAX_MONTH_START
        )
        months = pd.date_range(start=start_m, end=end_m, freq="MS")
        prior_mrr = 0.0

        for m_start in months:
            m_end = (m_start + pd.offsets.MonthEnd(0)).date()
            m_start_d = m_start.date()
            sub_end_d = sub.end_date if (sub.end_date is not None and not pd.isna(sub.end_date)) else None

            is_active = sub_end_d is None or sub_end_d > m_end
            churned_in_month = bool(sub.churn_flag) and sub_end_d is not None and (
                date(sub_end_d.year, sub_end_d.month, 1) == m_start_d
            )
            ending_mrr = float(sub.mrr_amount_usd) if is_active else 0.0
            ending_arr = ending_mrr * 12.0

            rows.append(
                {
                    "subscription_id": sub.subscription_id,
                    "account_id": sub.account_id,
                    "snapshot_month_start": m_start_d,
                    "snapshot_month_end": m_end,
                    "start_date": sub.start_date,
                    "end_date": sub_end_d,
                    "plan_tier": sub.plan_tier,
                    "billing_frequency": sub.billing_frequency,
                    "seats": int(sub.seats),
                    "contracted_mrr_usd": float(sub.mrr_amount_usd),
                    "mrr_amount_usd": ending_mrr,
                    "opening_mrr_usd": prior_mrr,
                    "arr_amount_usd": ending_arr,
                    "is_trial": bool(sub.is_trial),
                    "auto_renew_flag": bool(sub.auto_renew_flag),
                    "is_active_at_month_end": is_active,
                    "churned_in_month_flag": churned_in_month,
                    "dq_conflicting_movement_flag": bool(sub.dq_conflicting_movement_flag),
                }
            )
            prior_mrr = ending_mrr

    return pd.DataFrame(rows)


def transform_staging_tables() -> dict[str, int]:
    """Read raw.* tables, apply casts/DQ flags, and load staging.* idempotently."""
    engine = get_sqlalchemy_engine()
    with engine.connect() as sa_conn:
        raw_acc = pd.read_sql("SELECT * FROM raw.ravenstack_accounts ORDER BY _source_row_num", sa_conn)
        raw_subs = pd.read_sql("SELECT * FROM raw.ravenstack_subscriptions ORDER BY _source_row_num", sa_conn)
        raw_churn = pd.read_sql("SELECT * FROM raw.ravenstack_churn_events ORDER BY _source_row_num", sa_conn)
        raw_tickets = pd.read_sql("SELECT * FROM raw.ravenstack_support_tickets ORDER BY _source_row_num", sa_conn)
        raw_usage = pd.read_sql("SELECT * FROM raw.ravenstack_feature_usage ORDER BY _source_row_num", sa_conn)

    # 1. Accounts (with DQ-003 reconciliation flags)
    stg_acc = pd.DataFrame(
        {
            "account_id": raw_acc["account_id"].str.strip(),
            "account_name": raw_acc["account_name"].str.strip(),
            "industry": raw_acc["industry"].str.strip(),
            "country": raw_acc["country"].str.strip(),
            "signup_date": pd.to_datetime(raw_acc["signup_date"], format="%Y-%m-%d").dt.date,
            "referral_source": raw_acc["referral_source"].str.strip().str.lower(),
            "plan_tier": raw_acc["plan_tier"].str.strip(),
            "seats": raw_acc["seats"].astype(int),
            "is_trial": _parse_bool(raw_acc["is_trial"]),
            "raw_account_churn_flag": _parse_bool(raw_acc["churn_flag"]),
        }
    )

    # 2. Subscriptions (with DQ-004 & DQ-007)
    stg_subs = pd.DataFrame(
        {
            "subscription_id": raw_subs["subscription_id"].str.strip(),
            "account_id": raw_subs["account_id"].str.strip(),
            "start_date": pd.to_datetime(raw_subs["start_date"], format="%Y-%m-%d").dt.date,
            "end_date": pd.to_datetime(
                _clean_nullable_text(raw_subs["end_date"]), format="%Y-%m-%d", errors="raise"
            ).dt.date,
            "plan_tier": raw_subs["plan_tier"].str.strip(),
            "seats": raw_subs["seats"].astype(int),
            "mrr_amount_usd": raw_subs["mrr_amount"].astype(float),
            "arr_amount_usd": raw_subs["arr_amount"].astype(float),
            "is_trial": _parse_bool(raw_subs["is_trial"]),
            "upgrade_flag": _parse_bool(raw_subs["upgrade_flag"]),
            "downgrade_flag": _parse_bool(raw_subs["downgrade_flag"]),
            "churn_flag": _parse_bool(raw_subs["churn_flag"]),
            "billing_frequency": raw_subs["billing_frequency"].str.strip().str.lower(),
            "auto_renew_flag": _parse_bool(raw_subs["auto_renew_flag"]),
        }
    )
    expected_unit_price = stg_subs["plan_tier"].map(PLAN_UNIT_PRICES).fillna(0.0)
    stg_subs["unit_price_per_seat_usd"] = stg_subs.apply(
        lambda r: 0.0 if r["is_trial"] else round(r["mrr_amount_usd"] / r["seats"], 2),
        axis=1,
    )
    stg_subs["dq_conflicting_movement_flag"] = stg_subs["upgrade_flag"] & stg_subs["downgrade_flag"]
    stg_subs["dq_pricing_valid_flag"] = stg_subs.apply(
        lambda r: (r["mrr_amount_usd"] == 0.0)
        if r["is_trial"]
        else abs(r["mrr_amount_usd"] - (r["seats"] * PLAN_UNIT_PRICES[r["plan_tier"]])) < 0.01,
        axis=1,
    )
    stg_subs["dq_arr_valid_flag"] = (stg_subs["arr_amount_usd"] - stg_subs["mrr_amount_usd"] * 12.0).abs() < 0.01

    # 3. Churn Events (with DQ-006 NULL feedback_text preserved)
    stg_churn = pd.DataFrame(
        {
            "churn_event_id": raw_churn["churn_event_id"].str.strip(),
            "account_id": raw_churn["account_id"].str.strip(),
            "churn_date": pd.to_datetime(raw_churn["churn_date"], format="%Y-%m-%d").dt.date,
            "reason_code": raw_churn["reason_code"].str.strip().str.lower(),
            "refund_amount_usd": raw_churn["refund_amount_usd"].astype(float),
            "preceding_upgrade_flag": _parse_bool(raw_churn["preceding_upgrade_flag"]),
            "preceding_downgrade_flag": _parse_bool(raw_churn["preceding_downgrade_flag"]),
            "is_reactivation": _parse_bool(raw_churn["is_reactivation"]),
            "feedback_text": _clean_nullable_text(raw_churn["feedback_text"]),
        }
    )

    # Complete DQ-003 reconciliation flags on stg_accounts
    churned_sub_accounts = set(stg_subs.loc[stg_subs["churn_flag"], "account_id"])
    churn_event_accounts = set(stg_churn["account_id"])
    stg_acc["has_churned_subscription_flag"] = stg_acc["account_id"].isin(churned_sub_accounts)
    stg_acc["has_churn_event_flag"] = stg_acc["account_id"].isin(churn_event_accounts)
    stg_acc["dq_churn_indicator_conflict_flag"] = ~(
        (stg_acc["raw_account_churn_flag"] == stg_acc["has_churned_subscription_flag"])
        & (stg_acc["raw_account_churn_flag"] == stg_acc["has_churn_event_flag"])
    )

    # 4. Support Tickets (with DQ-005 NULL satisfaction_score preserved)
    stg_tickets = pd.DataFrame(
        {
            "ticket_id": raw_tickets["ticket_id"].str.strip(),
            "account_id": raw_tickets["account_id"].str.strip(),
            "submitted_at": pd.to_datetime(raw_tickets["submitted_at"], format="%Y-%m-%d").dt.date,
            "closed_at": pd.to_datetime(raw_tickets["closed_at"], format="%Y-%m-%d %H:%M:%S"),
            "resolution_time_hours": _parse_int(raw_tickets["resolution_time_hours"]),
            "priority": raw_tickets["priority"].str.strip().str.lower(),
            "first_response_time_minutes": _parse_int(raw_tickets["first_response_time_minutes"]),
            "satisfaction_score": _parse_nullable_int(raw_tickets["satisfaction_score"]),
            "escalation_flag": _parse_bool(raw_tickets["escalation_flag"]),
        }
    )

    # 5. Feature Usage (with DQ-001 duplicate usage_id flag & DQ-002 subscription window flag)
    stg_usage = pd.DataFrame(
        {
            "source_usage_id": raw_usage["usage_id"].str.strip(),
            "subscription_id": raw_usage["subscription_id"].str.strip(),
            "usage_date": pd.to_datetime(raw_usage["usage_date"], format="%Y-%m-%d").dt.date,
            "feature_name": raw_usage["feature_name"].str.strip().str.lower(),
            "usage_count": raw_usage["usage_count"].astype(int),
            "usage_duration_secs": raw_usage["usage_duration_secs"].astype(int),
            "error_count": raw_usage["error_count"].astype(int),
            "is_beta_feature": _parse_bool(raw_usage["is_beta_feature"]),
            "_source_row_num": raw_usage["_source_row_num"].astype(int),
        }
    )
    sub_lookup = stg_subs[["subscription_id", "account_id", "start_date", "end_date"]]
    stg_usage = stg_usage.merge(sub_lookup, on="subscription_id", how="left")

    def _window_status(row) -> str:
        if row["usage_date"] < row["start_date"]:
            return "before_start"
        if row["end_date"] is not None and not pd.isna(row["end_date"]) and row["usage_date"] > row["end_date"]:
            return "after_end"
        return "in_window"

    stg_usage["dq_usage_window_status"] = stg_usage.apply(_window_status, axis=1)
    stg_usage["is_within_sub_window"] = stg_usage["dq_usage_window_status"] == "in_window"
    stg_usage["dq_duplicate_usage_id_flag"] = stg_usage.duplicated(subset=["source_usage_id"], keep=False)

    # 6. Monthly Subscription Spine
    stg_sub_monthly = _build_subscription_monthly(stg_subs)

    # Write all staging tables inside a single idempotent transaction
    counts: dict[str, int] = {}
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                TRUNCATE TABLE
                    staging.stg_feature_usage,
                    staging.stg_support_tickets,
                    staging.stg_churn_events,
                    staging.stg_subscription_monthly,
                    staging.stg_subscriptions,
                    staging.stg_accounts
                RESTART IDENTITY CASCADE;
                """
            )

            acc_cols = [
                "account_id", "account_name", "industry", "country", "signup_date",
                "referral_source", "plan_tier", "seats", "is_trial",
                "raw_account_churn_flag", "has_churned_subscription_flag",
                "has_churn_event_flag", "dq_churn_indicator_conflict_flag",
            ]
            copy_rows(cur, "staging.stg_accounts", acc_cols, _to_python_records(stg_acc, acc_cols))
            counts["staging.stg_accounts"] = len(stg_acc)

            sub_cols = [
                "subscription_id", "account_id", "start_date", "end_date", "plan_tier",
                "seats", "mrr_amount_usd", "arr_amount_usd", "unit_price_per_seat_usd",
                "is_trial", "upgrade_flag", "downgrade_flag", "churn_flag",
                "billing_frequency", "auto_renew_flag", "dq_conflicting_movement_flag",
                "dq_pricing_valid_flag", "dq_arr_valid_flag",
            ]
            copy_rows(cur, "staging.stg_subscriptions", sub_cols, _to_python_records(stg_subs, sub_cols))
            counts["staging.stg_subscriptions"] = len(stg_subs)

            sm_cols = [
                "subscription_id", "account_id", "snapshot_month_start", "snapshot_month_end",
                "start_date", "end_date", "plan_tier", "billing_frequency", "seats",
                "contracted_mrr_usd", "mrr_amount_usd", "opening_mrr_usd", "arr_amount_usd",
                "is_trial", "auto_renew_flag", "is_active_at_month_end",
                "churned_in_month_flag", "dq_conflicting_movement_flag",
            ]
            copy_rows(cur, "staging.stg_subscription_monthly", sm_cols, _to_python_records(stg_sub_monthly, sm_cols))
            counts["staging.stg_subscription_monthly"] = len(stg_sub_monthly)

            churn_cols = [
                "churn_event_id", "account_id", "churn_date", "reason_code",
                "refund_amount_usd", "preceding_upgrade_flag", "preceding_downgrade_flag",
                "is_reactivation", "feedback_text",
            ]
            copy_rows(cur, "staging.stg_churn_events", churn_cols, _to_python_records(stg_churn, churn_cols))
            counts["staging.stg_churn_events"] = len(stg_churn)

            tkt_cols = [
                "ticket_id", "account_id", "submitted_at", "closed_at",
                "resolution_time_hours", "priority", "first_response_time_minutes",
                "satisfaction_score", "escalation_flag",
            ]
            copy_rows(cur, "staging.stg_support_tickets", tkt_cols, _to_python_records(stg_tickets, tkt_cols))
            counts["staging.stg_support_tickets"] = len(stg_tickets)

            usage_cols = [
                "source_usage_id", "subscription_id", "account_id", "usage_date",
                "feature_name", "usage_count", "usage_duration_secs", "error_count",
                "is_beta_feature", "is_within_sub_window", "dq_usage_window_status",
                "dq_duplicate_usage_id_flag", "_source_row_num",
            ]
            copy_rows(cur, "staging.stg_feature_usage", usage_cols, _to_python_records(stg_usage, usage_cols))
            counts["staging.stg_feature_usage"] = len(stg_usage)

        conn.commit()

    for tbl, cnt in counts.items():
        logger.info("Loaded %d rows into %s", cnt, tbl)
    return counts
