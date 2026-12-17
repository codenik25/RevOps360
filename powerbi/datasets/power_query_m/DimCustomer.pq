// Query: DimCustomer (Source: marts.dim_customer, 500 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_dim_customer = Source{[Schema="marts", Item="dim_customer"]}[Data],
    Typed = Table.TransformColumnTypes(marts_dim_customer, {
        {"customer_sk", Int64.Type},
        {"account_id", type text},
        {"account_name", type text},
        {"industry", type text},
        {"country", type text},
        {"signup_date", type date},
        {"signup_month_key", Int64.Type},
        {"channel_sk", Int64.Type},
        {"initial_plan_sk", Int64.Type},
        {"account_seats", Int64.Type},
        {"initial_is_trial", type logical},
        {"raw_account_churn_flag", type logical},
        {"has_churned_subscription_flag", type logical},
        {"has_churn_event_flag", type logical},
        {"dq_churn_indicator_conflict_flag", type logical}
    })
in
    Typed
