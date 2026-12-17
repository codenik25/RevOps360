// Query: FactSubscriptionMonthly (Source: marts.fact_subscription_monthly, 29,192 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_fsm = Source{[Schema="marts", Item="fact_subscription_monthly"]}[Data],
    Typed = Table.TransformColumnTypes(marts_fsm, {
        {"sub_month_sk", Int64.Type},
        {"snapshot_month_key", Int64.Type},
        {"subscription_id", type text},
        {"customer_sk", Int64.Type},
        {"plan_sk", Int64.Type},
        {"channel_sk", Int64.Type},
        {"start_date", type date},
        {"end_date", type date},
        {"seats", Int64.Type},
        {"contracted_mrr_usd", Currency.Type},
        {"mrr_amount_usd", Currency.Type},
        {"opening_mrr_usd", Currency.Type},
        {"arr_amount_usd", Currency.Type},
        {"is_trial", type logical},
        {"auto_renew_flag", type logical},
        {"is_active_at_month_end", type logical},
        {"churned_in_month_flag", type logical},
        {"dq_conflicting_movement_flag", type logical}
    })
in
    Typed
