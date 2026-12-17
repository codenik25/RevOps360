// Query: VwCohortRetentionMatrix (Source: marts.vw_cohort_retention_matrix, 300 rows)
// Standalone disconnected matrix table for Page 3 Cohort Retention Heatmap.
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_vw = Source{[Schema="marts", Item="vw_cohort_retention_matrix"]}[Data],
    Typed = Table.TransformColumnTypes(marts_vw, {
        {"cohort_year_month", type text},
        {"months_since_first_paid", Int64.Type},
        {"activity_year_month", type text},
        {"cohort_paying_accounts", Int64.Type},
        {"retained_paying_accounts", Int64.Type},
        {"logo_retention_pct", type number},
        {"cohort_initial_mrr_usd", Currency.Type},
        {"cohort_mrr_usd", Currency.Type},
        {"cohort_nrr_pct", type number}
    })
in
    Typed
