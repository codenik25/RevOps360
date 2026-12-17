// Query: FactChurnEvent (Source: marts.fact_churn_event, 600 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_fce = Source{[Schema="marts", Item="fact_churn_event"]}[Data],
    Typed = Table.TransformColumnTypes(marts_fce, {
        {"churn_event_sk", Int64.Type},
        {"churn_event_id", type text},
        {"customer_sk", Int64.Type},
        {"churn_date_key", Int64.Type},
        {"reason_code", type text},
        {"refund_amount_usd", Currency.Type},
        {"preceding_upgrade_flag", type logical},
        {"preceding_downgrade_flag", type logical},
        {"is_reactivation", type logical},
        {"feedback_text", type text}
    })
in
    Typed
