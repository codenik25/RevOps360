"""Comprehensive endpoint, KPI reconciliation, validation, and DQ tests for RevOps360 API."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from analytics.scripts.config import get_psycopg_connection


def test_health_and_database_connectivity(client: TestClient) -> None:
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["data_classification"] == "synthetic"

    rdb = client.get("/api/v1/health/database")
    assert rdb.status_code == 200
    db_body = rdb.json()
    assert db_body["database_connected"] is True
    assert db_body["database_name"] == "revops360"
    assert db_body["marts_view_count"] == 19
    assert db_body["marts_table_count"] == 11
    # Must never expose passwords or connection URLs
    assert "password" not in rdb.text.lower()


def test_openapi_and_cors_configuration(client: TestClient) -> None:
    ro = client.get("/api/v1/openapi.json")
    assert ro.status_code == 200
    paths = ro.json()["paths"]
    assert "/api/v1/executive/overview" in paths
    assert "/api/v1/revenue/mrr" in paths
    assert "/api/v1/data-quality/summary" in paths

    # Allowed CORS origin
    cors_ok = client.options(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert cors_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # Disallowed CORS origin must NOT be reflected
    cors_bad = client.options(
        "/api/v1/health",
        headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert cors_bad.headers.get("access-control-allow-origin") is None


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/v1/health",
        "/api/v1/health/database",
        "/api/v1/executive/overview",
        "/api/v1/executive/trends",
        "/api/v1/revenue/mrr",
        "/api/v1/revenue/growth",
        "/api/v1/revenue/by-plan",
        "/api/v1/revenue/by-region",
        "/api/v1/revenue/movements",
        "/api/v1/customers/summary",
        "/api/v1/customers/acquisition",
        "/api/v1/customers/segments",
        "/api/v1/customers/health",
        "/api/v1/retention/overview",
        "/api/v1/retention/cohorts",
        "/api/v1/retention/churn",
        "/api/v1/operations/support",
        "/api/v1/operations/feature-usage",
        "/api/v1/data-quality/summary",
        "/api/v1/data-quality/issues",
    ],
)
def test_all_20_endpoints_return_200(client: TestClient, endpoint: str) -> None:
    resp = client.get(endpoint)
    assert resp.status_code == 200, f"{endpoint} failed: {resp.text}"


def test_executive_and_revenue_reconcile_to_postgresql(client: TestClient) -> None:
    ov = client.get("/api/v1/executive/overview").json()
    assert ov["as_of_month"] == "2024-12"
    snap = ov["snapshot_kpis"]
    assert snap["mrr_usd"] == 10159608.0
    assert snap["arr_usd"] == 121915296.0
    assert snap["active_paying_accounts"] == 500
    assert snap["nrr_pct"] == 114.21
    assert snap["grr_pct"] == 98.07
    assert ov["data_classification"] == "synthetic"
    assert len(ov["pending_kpis"]) == 4

    # Trial exclusion & plan sum parity in Dec 2024
    by_plan = client.get("/api/v1/revenue/by-plan?start_date=2024-12-01&end_date=2024-12-31").json()
    assert sum(item["mrr_usd"] for item in by_plan["items"]) == 10159608.0

    # Filtered /revenue/mrr by plan sums to identical Dec 2024 MRR
    plan_total = 0.0
    for tier in ("Enterprise", "Pro", "Basic"):
        r = client.get(f"/api/v1/revenue/mrr?start_date=2024-12-01&end_date=2024-12-31&plan={tier}").json()
        assert len(r["items"]) == 1
        plan_total += r["items"][0]["mrr_usd"]
    assert plan_total == 10159608.0


def test_date_filters_empty_results_and_invalid_params(client: TestClient) -> None:
    # Valid 6-month filter
    r = client.get("/api/v1/revenue/mrr?start_date=2024-01-01&end_date=2024-06-30").json()
    assert r["pagination"]["total"] == 6
    assert r["items"][0]["year_month"] == "2024-01"
    assert r["items"][-1]["year_month"] == "2024-06"

    # Empty result for unknown plan / future date window
    empty_plan = client.get("/api/v1/revenue/mrr?plan=NonExistentPlan").json()
    assert empty_plan["items"] == []
    assert empty_plan["pagination"]["total"] == 0

    empty_dates = client.get("/api/v1/revenue/mrr?start_date=2030-01-01&end_date=2030-12-31").json()
    assert empty_dates["items"] == []
    assert empty_dates["pagination"]["total"] == 0

    # Inverted date range -> 422
    bad_range = client.get("/api/v1/revenue/mrr?start_date=2024-12-31&end_date=2024-01-01")
    assert bad_range.status_code == 422
    assert bad_range.json()["error"]["code"] == "INVALID_DATE_RANGE"

    # Invalid enum/bounds -> 422
    assert client.get("/api/v1/customers/health?risk_tier=Unknown").status_code == 422
    assert client.get("/api/v1/operations/support?priority=critical").status_code == 422
    assert client.get("/api/v1/revenue/mrr?page=0").status_code == 422


def test_pagination_and_heuristic_risk_disclaimers(client: TestClient) -> None:
    p1 = client.get("/api/v1/customers/health?page=1&page_size=5").json()
    p2 = client.get("/api/v1/customers/health?page=2&page_size=5").json()
    assert p1["pagination"]["total"] == 500
    assert p1["pagination"]["total_pages"] == 100
    assert len(p1["items"]) == 5
    assert len(p2["items"]) == 5
    assert p1["items"][0]["account_id"] != p2["items"][0]["account_id"]

    # Heuristic risk score must never claim to be a calibrated probability
    for row in p1["items"]:
        assert row["is_calibrated_probability"] is False
        assert row["score_type"] == "heuristic_explainable_index"

    # Gross Revenue CLV disclaimer on /customers/summary
    csum = client.get("/api/v1/customers/summary").json()
    assert csum["total_accounts"] == 500
    assert "Gross Margin" in csum["clv_disclaimer"]


def test_churn_separation_and_data_quality_accuracy(client: TestClient) -> None:
    churn = client.get("/api/v1/retention/churn?start_date=2024-12-01&end_date=2024-12-31").json()
    dec = churn["monthly_churn"][0]
    assert dec["customer_churn_rate_pct"] == 0.0
    assert dec["subscription_churn_rate_pct"] == 2.49
    assert len(churn["churn_reasons"]) == 6

    dq = client.get("/api/v1/data-quality/summary").json()
    assert dq["data_classification"] == "synthetic"
    assert dq["churn_modeling_gate"] == "REJECT_SUPERVISED_CLASSIFIER"
    m = dq["dq_metrics"]
    assert m["dq001_colliding_usage_id_rows"] == 42
    assert m["dq002_out_of_window_usage_rows"] == 19432
    assert m["dq003_conflicting_churn_accounts"] == 400
    assert m["dq004_conflicting_upgrade_downgrade_subs"] == 23
    assert m["dq005_null_csat_tickets"] == 825
    assert m["dq006_null_feedback_churn_events"] == 148
    assert m["dq007_invalid_pricing_or_arr_rows"] == 0
    assert m["dq008_tickets_before_signup"] == 1077

    # Cross-check live PostgreSQL count for dq001
    with get_psycopg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM marts.fact_feature_usage_daily WHERE dq_duplicate_usage_id_flag;")
            assert int(cur.fetchone()[0]) == m["dq001_colliding_usage_id_rows"]

    issues = client.get("/api/v1/data-quality/issues?severity=critical").json()
    assert len(issues["items"]) == 2
    assert {i["issue_id"] for i in issues["items"]} == {"DQ-002", "DQ-003"}
