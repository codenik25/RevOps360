// Query: DimDate (Source: marts.dim_date, 1,461 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_dim_date = Source{[Schema="marts", Item="dim_date"]}[Data],
    Typed = Table.TransformColumnTypes(marts_dim_date, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"year_num", Int64.Type},
        {"quarter_num", Int64.Type},
        {"year_quarter", type text},
        {"month_num", Int64.Type},
        {"month_name", type text},
        {"year_month", type text},
        {"month_start_date", type date},
        {"month_end_date", type date},
        {"is_month_end", type logical}
    })
in
    Typed
