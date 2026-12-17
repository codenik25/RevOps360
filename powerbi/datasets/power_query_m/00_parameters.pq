// ============================================================================
// RevOps360 Power Query (M) — PostgreSQL 16 Connection & Dimension/Fact Queries
// Server: localhost:5432 | Database: revops360 | Schema: marts
// Note: Power BI Desktop stores PostgreSQL credentials per-user outside source
//       control; never embed passwords in M scripts.
// ============================================================================

// Parameter: PostgresServer
"localhost:5432" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// Parameter: PostgresDatabase
"revops360" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
