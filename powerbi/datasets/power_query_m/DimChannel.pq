// Query: DimChannel (Source: marts.dim_channel, 5 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_dim_channel = Source{[Schema="marts", Item="dim_channel"]}[Data],
    Typed = Table.TransformColumnTypes(marts_dim_channel, {
        {"channel_sk", Int64.Type},
        {"channel_code", type text},
        {"channel_group", type text},
        {"is_paid_channel", type logical}
    })
in
    Typed
