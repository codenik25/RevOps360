// Query: FactFeatureUsageDaily (Source: marts.fact_feature_usage_daily, 25,000 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_ffu = Source{[Schema="marts", Item="fact_feature_usage_daily"]}[Data],
    Typed = Table.TransformColumnTypes(marts_ffu, {
        {"usage_sk", Int64.Type},
        {"source_usage_id", type text},
        {"subscription_id", type text},
        {"customer_sk", Int64.Type},
        {"plan_sk", Int64.Type},
        {"usage_date_key", Int64.Type},
        {"feature_name", type text},
        {"usage_count", Int64.Type},
        {"usage_duration_secs", Int64.Type},
        {"error_count", Int64.Type},
        {"is_beta_feature", type logical},
        {"is_within_sub_window", type logical},
        {"dq_usage_window_status", type text},
        {"dq_duplicate_usage_id_flag", type logical}
    })
in
    Typed
