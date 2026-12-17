// Query: VwCustomerLifetimeValue (Source: marts.vw_customer_lifetime_value, 21 rows)
// Standalone segment summary table for Page 3 Gross Revenue CLV (Gross Margin TBD = 100%).
let
    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),
    marts_vw = Source{[Schema="marts", Item="vw_customer_lifetime_value"]}[Data],
    Typed = Table.TransformColumnTypes(marts_vw, {
        {"segment_type", type text},
        {"segment_value", type text},
        {"latest_paying_accounts", Int64.Type},
        {"latest_mrr_usd", Currency.Type},
        {"latest_arpc_usd", Currency.Type},
        {"avg_monthly_logo_churn_pct", type number},
        {"gross_revenue_clv_logo_usd", Currency.Type},
        {"avg_monthly_sub_churn_pct", type number},
        {"sub_churn_implied_clv_usd", Currency.Type},
        {"avg_realized_cumulative_mrr_usd", Currency.Type}
    })
in
    Typed
