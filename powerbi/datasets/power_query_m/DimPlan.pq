// Query: DimPlan (Source: marts.dim_plan, 18 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_dim_plan = Source{[Schema="marts", Item="dim_plan"]}[Data],
    Typed = Table.TransformColumnTypes(marts_dim_plan, {
        {"plan_sk", Int64.Type},
        {"plan_tier", type text},
        {"billing_frequency", type text},
        {"is_trial_plan", type logical},
        {"unit_price_per_seat_usd", Currency.Type},
        {"tier_rank", Int64.Type}
    })
in
    Typed
