// Query: FactSupportTicket (Source: marts.fact_support_ticket, 2,000 rows)
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_fst = Source{[Schema="marts", Item="fact_support_ticket"]}[Data],
    Typed = Table.TransformColumnTypes(marts_fst, {
        {"ticket_sk", Int64.Type},
        {"ticket_id", type text},
        {"customer_sk", Int64.Type},
        {"submitted_date_key", Int64.Type},
        {"closed_date_key", Int64.Type},
        {"submitted_at", type date},
        {"closed_at", type datetime},
        {"priority", type text},
        {"resolution_time_hours", Int64.Type},
        {"first_response_time_minutes", Int64.Type},
        {"satisfaction_score", Int64.Type},
        {"escalation_flag", type logical}
    })
in
    Typed
