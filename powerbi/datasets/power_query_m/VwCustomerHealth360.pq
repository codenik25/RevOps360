// Query: VwCustomerHealth360 (Source: marts.vw_customer_health_360, 500 rows)
// Linked 1:1 with DimCustomer[customer_sk] for Page 4 Customer Health & Page 5 DQ visibility.
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_vw = Source{[Schema="marts", Item="vw_customer_health_360"]}[Data],
    Typed = Table.TransformColumnTypes(marts_vw, {
        {"customer_sk", Int64.Type},
        {"account_id", type text},
        {"account_name", type text},
        {"industry", type text},
        {"country", type text},
        {"signup_date", type date},
        {"channel_code", type text},
        {"current_mrr_usd", Currency.Type},
        {"current_arr_usd", Currency.Type},
        {"current_active_paid_subs", Int64.Type},
        {"current_paid_seats", Int64.Type},
        {"lifetime_subscriptions", Int64.Type},
        {"lifetime_churned_paid_subs", Int64.Type},
        {"raw_account_churn_flag", type logical},
        {"has_churned_subscription_flag", type logical},
        {"has_churn_event_flag", type logical},
        {"dq_churn_indicator_conflict_flag", type logical},
        {"total_churn_events", Int64.Type},
        {"total_refund_usd", Currency.Type},
        {"has_reactivation_event", type logical},
        {"total_tickets", Int64.Type},
        {"high_urgent_tickets", Int64.Type},
        {"escalated_tickets", Int64.Type},
        {"avg_resolution_hours", type number},
        {"csat_rated_tickets", Int64.Type},
        {"avg_satisfaction_score", type number},
        {"total_usage_events", Int64.Type},
        {"in_window_usage_events", Int64.Type},
        {"distinct_features_used", Int64.Type},
        {"total_usage_count", Int64.Type},
        {"total_error_count", Int64.Type}
    })
in
    Typed
