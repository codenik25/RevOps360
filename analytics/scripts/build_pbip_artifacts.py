"""Generate clean, Git-friendly Power BI Project (.pbip) TMDL + PBIR-Legacy artifacts."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DASH_DIR = PROJECT_ROOT / "powerbi" / "dashboards"
SM_DIR = DASH_DIR / "RevOps360.SemanticModel"
SM_DEF = SM_DIR / "definition"
TABLES_DIR = SM_DEF / "tables"
REP_DIR = DASH_DIR / "RevOps360.Report"


def _uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"revops360.powerbi.{seed}"))


def _col_block(
    name: str,
    dtype: str,
    source_col: str,
    summarize: str = "none",
    fmt: str | None = None,
    is_key: bool = False,
    is_hidden: bool = False,
    sort_by: str | None = None,
) -> str:
    lines = [f"\tcolumn {name}", f"\t\tdataType: {dtype}"]
    if is_key:
        lines.append("\t\tisKey")
    if is_hidden:
        lines.append("\t\tisHidden")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: {sort_by}")
    lines.append(f"\t\tlineageTag: {_uid('col.' + source_col + '.' + name)}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    lines.append(f"\t\tsourceColumn: {source_col}")
    lines.append("")
    return "\n".join(lines)


def _measure_block(
    name: str,
    expr: str,
    fmt: str,
    folder: str,
    description: str,
) -> str:
    q_name = f"'{name}'" if any(ch in name for ch in " %-()") else name
    indented_expr = "\n".join(f"\t\t\t{line}" for line in expr.strip().splitlines())
    lines = [
        f"\t/// {description}",
        f"\tmeasure {q_name} =",
        indented_expr,
        f"\t\tformatString: {fmt}",
        f"\t\tdisplayFolder: {folder}",
        f"\t\tlineageTag: {_uid('measure.' + name)}",
        "",
    ]
    return "\n".join(lines)


def _partition_m(table_name: str, m_item: str) -> str:
    return (
        f"\tpartition {table_name} = m\n"
        f"\t\tmode: import\n"
        f"\t\tsource =\n"
        f"\t\t\tlet\n"
        f'\t\t\t    Source = PostgreSQL.Database(PostgresServer, PostgresDatabase),\n'
        f'\t\t\t    Data = Source{{[Schema="marts",Item="{m_item}"]}}[Data]\n'
        f"\t\t\tin\n"
        f"\t\t\t    Data\n"
    )


def _write_table_tmdl(
    table_name: str,
    m_item: str,
    columns: list[dict],
    measures: list[dict] | None = None,
    data_category: str | None = None,
) -> None:
    lines = [f"table {table_name}", f"\tlineageTag: {_uid('table.' + table_name)}"]
    if data_category:
        lines.append(f"\tdataCategory: {data_category}")
    lines.append("")
    for m in measures or []:
        lines.append(_measure_block(**m))
    for c in columns:
        lines.append(_col_block(**c))
    lines.append(_partition_m(table_name, m_item))
    (TABLES_DIR / f"{table_name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def build_pbip() -> dict:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    REP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. RevOps360.pbip
    pbip = {
        "version": "1.0",
        "artifacts": [{"report": {"path": "RevOps360.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }
    (DASH_DIR / "RevOps360.pbip").write_text(json.dumps(pbip, indent=2), encoding="utf-8")

    # 2. SemanticModel metadata
    (SM_DIR / "definition.pbism").write_text(
        json.dumps({"version": "1.0", "settings": {}}, indent=2), encoding="utf-8"
    )
    (SM_DEF / "database.tmdl").write_text(
        "database RevOps360\n\tcompatibilityLevel: 1567\n", encoding="utf-8"
    )

    table_names = [
        "DimDate",
        "DimCustomer",
        "DimPlan",
        "DimChannel",
        "FactSubscriptionMonthly",
        "VwAccountMonthlyMRR",
        "FactSupportTicket",
        "FactFeatureUsageDaily",
        "FactChurnEvent",
        "VwCohortRetentionMatrix",
        "VwCustomerLifetimeValue",
        "VwCustomerHealth360",
    ]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdiscourageImplicitMeasures",
        "",
    ]
    for tn in table_names:
        model_lines.append(f"ref table {tn}")
    model_lines.append("")
    (SM_DEF / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")

    expressions_tmdl = (
        'expression PostgresServer = "localhost:5432" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {_uid('expr.PostgresServer')}\n\n"
        'expression PostgresDatabase = "revops360" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {_uid('expr.PostgresDatabase')}\n"
    )
    (SM_DEF / "expressions.tmdl").write_text(expressions_tmdl, encoding="utf-8")

    # 3. Relationships (Star schema, zero ambiguous active paths)
    rels = [
        ("FactSubscriptionMonthly", "snapshot_month_key", "DimDate", "date_key", True),
        ("FactSubscriptionMonthly", "customer_sk", "DimCustomer", "customer_sk", True),
        ("FactSubscriptionMonthly", "plan_sk", "DimPlan", "plan_sk", True),
        ("FactSubscriptionMonthly", "channel_sk", "DimChannel", "channel_sk", False),  # via DimCustomer
        ("VwAccountMonthlyMRR", "snapshot_month_key", "DimDate", "date_key", True),
        ("VwAccountMonthlyMRR", "customer_sk", "DimCustomer", "customer_sk", True),
        ("FactSupportTicket", "submitted_date_key", "DimDate", "date_key", True),
        ("FactSupportTicket", "closed_date_key", "DimDate", "date_key", False),
        ("FactSupportTicket", "customer_sk", "DimCustomer", "customer_sk", True),
        ("FactFeatureUsageDaily", "usage_date_key", "DimDate", "date_key", True),
        ("FactFeatureUsageDaily", "customer_sk", "DimCustomer", "customer_sk", True),
        ("FactFeatureUsageDaily", "plan_sk", "DimPlan", "plan_sk", True),
        ("FactChurnEvent", "churn_date_key", "DimDate", "date_key", True),
        ("FactChurnEvent", "customer_sk", "DimCustomer", "customer_sk", True),
        ("DimCustomer", "channel_sk", "DimChannel", "channel_sk", True),
        ("DimCustomer", "signup_month_key", "DimDate", "date_key", False),  # USERELATIONSHIP for signups
        ("DimCustomer", "initial_plan_sk", "DimPlan", "plan_sk", False),
        ("VwCustomerHealth360", "customer_sk", "DimCustomer", "customer_sk", True),
    ]
    rel_lines: list[str] = []
    for f_tbl, f_col, t_tbl, t_col, active in rels:
        rel_lines.append(f"relationship {_uid(f'rel.{f_tbl}.{f_col}->{t_tbl}.{t_col}')}")
        rel_lines.append(f"\tfromColumn: {f_tbl}.{f_col}")
        rel_lines.append(f"\ttoColumn: {t_tbl}.{t_col}")
        if not active:
            rel_lines.append("\tisActive: false")
        if f_tbl == "VwCustomerHealth360" and t_tbl == "DimCustomer":
            rel_lines.append("\tfromCardinality: one")
            rel_lines.append("\ttoCardinality: one")
        rel_lines.append("")
    (SM_DEF / "relationships.tmdl").write_text("\n".join(rel_lines), encoding="utf-8")

    # 4. Measures grouped onto appropriate fact/anchor tables
    rev_measures = [
        {
            "name": "MRR",
            "expr": """
VAR _MaxSelectedKey = MAX(DimDate[date_key])
VAR _EffectiveSnapshotKey =
    CALCULATE(
        MAX(FactSubscriptionMonthly[snapshot_month_key]),
        REMOVEFILTERS(DimPlan),
        REMOVEFILTERS(DimCustomer),
        REMOVEFILTERS(DimChannel),
        DimDate[date_key] <= _MaxSelectedKey
    )
RETURN
CALCULATE(
    SUM(FactSubscriptionMonthly[mrr_amount_usd]),
    FactSubscriptionMonthly[is_trial] = FALSE(),
    FactSubscriptionMonthly[is_active_at_month_end] = TRUE(),
    FactSubscriptionMonthly[snapshot_month_key] = _EffectiveSnapshotKey
)""",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "KPI-001: Ending paid Monthly Recurring Revenue (excludes trial subscriptions).",
        },
        {
            "name": "ARR",
            "expr": "[MRR] * 12",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "KPI-002: Annualized Recurring Revenue (MRR x 12).",
        },
        {
            "name": "Prior Month MRR",
            "expr": """
VAR _MaxSelectedKey = MAX(DimDate[date_key])
VAR _EffectiveDate =
    CALCULATE(
        MAX(DimDate[month_end_date]),
        FILTER(
            ALL(DimDate),
            DimDate[date_key] = CALCULATE(
                MAX(FactSubscriptionMonthly[snapshot_month_key]),
                REMOVEFILTERS(DimPlan),
                REMOVEFILTERS(DimCustomer),
                REMOVEFILTERS(DimChannel),
                DimDate[date_key] <= _MaxSelectedKey
            )
        )
    )
VAR _PriorMonthEnd = EOMONTH(_EffectiveDate, -1)
VAR _PriorKey = YEAR(_PriorMonthEnd) * 10000 + MONTH(_PriorMonthEnd) * 100 + DAY(_PriorMonthEnd)
RETURN
CALCULATE(
    SUM(FactSubscriptionMonthly[mrr_amount_usd]),
    FactSubscriptionMonthly[is_trial] = FALSE(),
    FactSubscriptionMonthly[is_active_at_month_end] = TRUE(),
    REMOVEFILTERS(DimDate),
    FactSubscriptionMonthly[snapshot_month_key] = _PriorKey
)""",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "Prior month-end paid MRR for MoM growth calculations.",
        },
        {
            "name": "MoM MRR Growth %",
            "expr": """
VAR _Curr = [MRR]
VAR _Prev = [Prior Month MRR]
RETURN
IF(ISBLANK(_Prev) || _Prev = 0, BLANK(), DIVIDE(_Curr - _Prev, _Prev))""",
            "fmt": "0.00%",
            "folder": "01_Revenue",
            "description": "KPI-003: Month-over-month MRR percentage growth.",
        },
        {
            "name": "Revenue by Plan",
            "expr": "[MRR]",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "Paid MRR sliced by DimPlan tier and billing frequency.",
        },
        {
            "name": "Revenue by Region",
            "expr": "[MRR]",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "Paid MRR sliced by DimCustomer country.",
        },
        {
            "name": "Opening Paid Subscriptions",
            "expr": """
CALCULATE(
    COUNTROWS(FactSubscriptionMonthly),
    FactSubscriptionMonthly[is_trial] = FALSE(),
    FactSubscriptionMonthly[opening_mrr_usd] > 0
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Paid subscriptions active at opening of period.",
        },
        {
            "name": "Churned Paid Subscriptions",
            "expr": """
CALCULATE(
    COUNTROWS(FactSubscriptionMonthly),
    FactSubscriptionMonthly[is_trial] = FALSE(),
    FactSubscriptionMonthly[churned_in_month_flag] = TRUE(),
    FactSubscriptionMonthly[opening_mrr_usd] > 0
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Opening paid subscriptions cancelled during the period.",
        },
        {
            "name": "Subscription Churn %",
            "expr": """
VAR _OpenSubs = [Opening Paid Subscriptions]
RETURN
IF(_OpenSubs = 0 || ISBLANK(_OpenSubs), BLANK(), DIVIDE([Churned Paid Subscriptions], _OpenSubs))""",
            "fmt": "0.00%",
            "folder": "02_Customer",
            "description": "Subscription-level churn rate (kept separate from Account Logo Churn %).",
        },
        {
            "name": "DQ Simultaneous Upgrade-Downgrade Sub-Months",
            "expr": """
CALCULATE(
    COUNTROWS(FactSubscriptionMonthly),
    FactSubscriptionMonthly[dq_conflicting_movement_flag] = TRUE()
)""",
            "fmt": "#,##0",
            "folder": "05_Data_Quality",
            "description": "DQ-004: Subscription-months flagged with simultaneous upgrade and downgrade flags.",
        },
    ]

    acct_measures = [
        {
            "name": "New MRR",
            "expr": "SUM(VwAccountMonthlyMRR[new_mrr_usd])",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "First-month MRR from brand-new paying accounts.",
        },
        {
            "name": "Expansion MRR",
            "expr": "SUM(VwAccountMonthlyMRR[expansion_mrr_usd])",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "KPI-015: Incremental MRR from existing paying accounts.",
        },
        {
            "name": "Reactivated MRR",
            "expr": "SUM(VwAccountMonthlyMRR[reactivated_mrr_usd])",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "MRR from accounts returning to paid status after dropping to zero.",
        },
        {
            "name": "Contraction MRR",
            "expr": "SUM(VwAccountMonthlyMRR[contraction_mrr_usd])",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "MRR reduction on retained paying accounts (includes partial sub cancellations).",
        },
        {
            "name": "Churned MRR",
            "expr": "SUM(VwAccountMonthlyMRR[account_churned_mrr_usd])",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "Opening MRR lost from accounts dropping to zero active paid subscriptions.",
        },
        {
            "name": "Net New MRR",
            "expr": "[New MRR] + [Expansion MRR] + [Reactivated MRR] - [Contraction MRR] - [Churned MRR]",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "Net MRR change reconciled to New + Expansion + Reactivated - Contraction - Churned.",
        },
        {
            "name": "Active Paying Customers",
            "expr": """
VAR _MaxSelectedKey = MAX(DimDate[date_key])
VAR _EffectiveSnapshotKey =
    CALCULATE(
        MAX(VwAccountMonthlyMRR[snapshot_month_key]),
        REMOVEFILTERS(DimCustomer),
        REMOVEFILTERS(DimChannel),
        DimDate[date_key] <= _MaxSelectedKey
    )
RETURN
CALCULATE(
    DISTINCTCOUNT(VwAccountMonthlyMRR[customer_sk]),
    VwAccountMonthlyMRR[is_ending_paying_account] = TRUE(),
    VwAccountMonthlyMRR[snapshot_month_key] = _EffectiveSnapshotKey
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Paying accounts holding >=1 active non-trial subscription at snapshot month-end.",
        },
        {
            "name": "ARPC",
            "expr": "DIVIDE([MRR], [Active Paying Customers])",
            "fmt": "$#,##0.00",
            "folder": "01_Revenue",
            "description": "KPI-008: Average Revenue Per Active Paying Customer.",
        },
        {
            "name": "New Customers",
            "expr": """
CALCULATE(
    DISTINCTCOUNT(VwAccountMonthlyMRR[customer_sk]),
    VwAccountMonthlyMRR[is_new_paying_account] = TRUE()
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Accounts entering paid status for the first time.",
        },
        {
            "name": "Opening Paying Customers",
            "expr": """
CALCULATE(
    COUNTROWS(VwAccountMonthlyMRR),
    VwAccountMonthlyMRR[is_opening_paying_account] = TRUE()
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Opening base of paying accounts at start of month.",
        },
        {
            "name": "Account Logo Churned Customers",
            "expr": """
CALCULATE(
    COUNTROWS(VwAccountMonthlyMRR),
    VwAccountMonthlyMRR[is_account_logo_churn] = TRUE()
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Opening paying accounts dropping to zero active paid subscriptions.",
        },
        {
            "name": "Retained Opening Customers",
            "expr": """
CALCULATE(
    COUNTROWS(VwAccountMonthlyMRR),
    VwAccountMonthlyMRR[is_retained_opening_account] = TRUE()
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Opening paying accounts remaining active at month-end.",
        },
        {
            "name": "Account Logo Churn %",
            "expr": """
VAR _Open = [Opening Paying Customers]
RETURN
IF(_Open = 0 || ISBLANK(_Open), BLANK(), DIVIDE([Account Logo Churned Customers], _Open))""",
            "fmt": "0.00%",
            "folder": "02_Customer",
            "description": "KPI-004: Opening-base customer logo churn rate.",
        },
        {
            "name": "Customer Retention %",
            "expr": """
VAR _Open = [Opening Paying Customers]
RETURN
IF(_Open = 0 || ISBLANK(_Open), BLANK(), DIVIDE([Retained Opening Customers], _Open))""",
            "fmt": "0.00%",
            "folder": "02_Customer",
            "description": "KPI-005: Opening-base customer retention rate (1 - Account Logo Churn %).",
        },
        {
            "name": "Opening Cohort MRR",
            "expr": """
CALCULATE(
    SUM(VwAccountMonthlyMRR[opening_mrr_usd]),
    VwAccountMonthlyMRR[is_opening_paying_account] = TRUE()
)""",
            "fmt": "$#,##0.00",
            "folder": "03_Retention",
            "description": "Opening MRR of the t-1 paying cohort.",
        },
        {
            "name": "NRR %",
            "expr": """
VAR _OpenMRR = [Opening Cohort MRR]
RETURN
IF(_OpenMRR = 0 || ISBLANK(_OpenMRR), BLANK(), DIVIDE(_OpenMRR + [Expansion MRR] - [Contraction MRR] - [Churned MRR], _OpenMRR))""",
            "fmt": "0.00%",
            "folder": "03_Retention",
            "description": "KPI-009: Net Revenue Retention evaluated strictly on opening paying cohort.",
        },
        {
            "name": "GRR %",
            "expr": """
VAR _OpenMRR = [Opening Cohort MRR]
RETURN
IF(_OpenMRR = 0 || ISBLANK(_OpenMRR), BLANK(), DIVIDE(_OpenMRR - [Contraction MRR] - [Churned MRR], _OpenMRR))""",
            "fmt": "0.00%",
            "folder": "03_Retention",
            "description": "KPI-010: Gross Revenue Retention evaluated strictly on opening paying cohort (<=100%).",
        },
        {
            "name": "Gross Revenue CLV",
            "expr": """
// Gross Margin % is TBD (100% Gross Revenue CLV). Returns BLANK if logo churn = 0%.
VAR _Arpc = [ARPC]
VAR _LogoChurn = [Account Logo Churn %]
RETURN
IF(ISBLANK(_LogoChurn) || _LogoChurn = 0, BLANK(), DIVIDE(_Arpc, _LogoChurn))""",
            "fmt": "$#,##0.00",
            "folder": "02_Customer",
            "description": "KPI-007: Dynamic Gross Revenue CLV (100% margin assumption; not profit-based CLV).",
        },
    ]

    cust_measures = [
        {
            "name": "Customer Acquisition Trend",
            "expr": """
CALCULATE(
    COUNTROWS(DimCustomer),
    USERELATIONSHIP(DimCustomer[signup_month_key], DimDate[date_key])
)""",
            "fmt": "#,##0",
            "folder": "02_Customer",
            "description": "Monthly account signups via inactive signup_month_key relationship.",
        },
        {
            "name": "DQ Conflicting Churn Accounts",
            "expr": """
CALCULATE(
    COUNTROWS(DimCustomer),
    DimCustomer[dq_churn_indicator_conflict_flag] = TRUE()
)""",
            "fmt": "#,##0",
            "folder": "05_Data_Quality",
            "description": "DQ-003: Accounts with conflicting raw churn flags (400 / 500).",
        },
    ]

    ticket_measures = [
        {
            "name": "Support Ticket Volume",
            "expr": "COUNTROWS(FactSupportTicket)",
            "fmt": "#,##0",
            "folder": "04_Operations",
            "description": "Total customer support tickets submitted.",
        },
        {
            "name": "Average Resolution Time",
            "expr": "AVERAGE(FactSupportTicket[resolution_time_hours])",
            "fmt": "0.00",
            "folder": "04_Operations",
            "description": "Mean support ticket resolution time in hours.",
        },
        {
            "name": "Average Satisfaction Score",
            "expr": "AVERAGE(FactSupportTicket[satisfaction_score])",
            "fmt": "0.00",
            "folder": "04_Operations",
            "description": "Mean CSAT (DQ-005: NULLs preserved; observed scores 3-5 only).",
        },
        {
            "name": "CSAT Response Rate %",
            "expr": "DIVIDE(COUNT(FactSupportTicket[satisfaction_score]), [Support Ticket Volume])",
            "fmt": "0.00%",
            "folder": "04_Operations",
            "description": "Share of tickets with a non-null CSAT rating.",
        },
        {
            "name": "DQ Null CSAT Tickets",
            "expr": "CALCULATE(COUNTROWS(FactSupportTicket), ISBLANK(FactSupportTicket[satisfaction_score]))",
            "fmt": "#,##0",
            "folder": "05_Data_Quality",
            "description": "DQ-005: Support tickets with missing satisfaction_score (825 / 2,000).",
        },
        {
            "name": "DQ Tickets Before Account Signup",
            "expr": """
CALCULATE(
    COUNTROWS(FactSupportTicket),
    FILTER(FactSupportTicket, FactSupportTicket[submitted_at] < RELATED(DimCustomer[signup_date]))
)""",
            "fmt": "#,##0",
            "folder": "05_Data_Quality",
            "description": "Tickets submitted before account signup_date (1,077 / 2,000).",
        },
    ]

    usage_measures = [
        {
            "name": "Feature Usage Volume",
            "expr": "SUM(FactFeatureUsageDaily[usage_count])",
            "fmt": "#,##0",
            "folder": "04_Operations",
            "description": "Total product feature usage counts across telemetry events.",
        },
        {
            "name": "Feature Error Rate per 100 Uses",
            "expr": "DIVIDE(SUM(FactFeatureUsageDaily[error_count]) * 100, [Feature Usage Volume])",
            "fmt": "0.00",
            "folder": "04_Operations",
            "description": "Application errors per 100 feature invocations.",
        },
        {
            "name": "DQ Out-of-Window Usage Events",
            "expr": "CALCULATE(COUNTROWS(FactFeatureUsageDaily), FactFeatureUsageDaily[is_within_sub_window] = FALSE())",
            "fmt": "#,##0",
            "folder": "05_Data_Quality",
            "description": "DQ-002: Telemetry rows outside subscription active windows (19,432 / 25,000).",
        },
        {
            "name": "DQ Duplicate Usage ID Rows",
            "expr": "CALCULATE(COUNTROWS(FactFeatureUsageDaily), FactFeatureUsageDaily[dq_duplicate_usage_id_flag] = TRUE())",
            "fmt": "#,##0",
            "folder": "05_Data_Quality",
            "description": "DQ-001: Rows involved in duplicate source_usage_id collisions (42 / 25,000).",
        },
    ]

    cohort_measures = [
        {
            "name": "Cohort Retention %",
            "expr": "AVERAGE(VwCohortRetentionMatrix[logo_retention_pct]) / 100",
            "fmt": "0.00%",
            "folder": "03_Retention",
            "description": "Cohort paying logo retention % from marts.vw_cohort_retention_matrix.",
        },
        {
            "name": "Cohort Net Dollar Retention %",
            "expr": "AVERAGE(VwCohortRetentionMatrix[cohort_nrr_pct]) / 100",
            "fmt": "0.00%",
            "folder": "03_Retention",
            "description": "Cohort net dollar retention % from marts.vw_cohort_retention_matrix.",
        },
    ]

    clv_measures = [
        {
            "name": "Gross Revenue CLV (Segment Table)",
            "expr": "SELECTEDVALUE(VwCustomerLifetimeValue[gross_revenue_clv_logo_usd])",
            "fmt": "$#,##0.00",
            "folder": "02_Customer",
            "description": "KPI-007 segment Gross Revenue CLV (100% margin TBD; NULL if 0% logo churn).",
        },
        {
            "name": "Sub-Churn Implied Gross Revenue CLV",
            "expr": "SELECTEDVALUE(VwCustomerLifetimeValue[sub_churn_implied_clv_usd])",
            "fmt": "$#,##0.00",
            "folder": "02_Customer",
            "description": "Supplementary Gross Revenue CLV using subscription-level churn rate.",
        },
    ]

    # 5. Write Table TMDLs
    _write_table_tmdl(
        "DimDate",
        "dim_date",
        data_category="Time",
        columns=[
            {"name": "date_key", "dtype": "int64", "source_col": "date_key", "is_key": True, "fmt": "0"},
            {"name": "full_date", "dtype": "dateTime", "source_col": "full_date", "fmt": "Short Date"},
            {"name": "year_num", "dtype": "int64", "source_col": "year_num", "fmt": "0"},
            {"name": "quarter_num", "dtype": "int64", "source_col": "quarter_num", "fmt": "0"},
            {"name": "year_quarter", "dtype": "string", "source_col": "year_quarter"},
            {"name": "month_num", "dtype": "int64", "source_col": "month_num", "fmt": "0"},
            {"name": "month_name", "dtype": "string", "source_col": "month_name", "sort_by": "month_num"},
            {"name": "year_month", "dtype": "string", "source_col": "year_month"},
            {"name": "month_start_date", "dtype": "dateTime", "source_col": "month_start_date", "fmt": "Short Date"},
            {"name": "month_end_date", "dtype": "dateTime", "source_col": "month_end_date", "fmt": "Short Date"},
            {"name": "is_month_end", "dtype": "boolean", "source_col": "is_month_end"},
        ],
    )

    _write_table_tmdl(
        "DimCustomer",
        "dim_customer",
        measures=cust_measures,
        columns=[
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_key": True, "fmt": "0"},
            {"name": "account_id", "dtype": "string", "source_col": "account_id"},
            {"name": "account_name", "dtype": "string", "source_col": "account_name"},
            {"name": "industry", "dtype": "string", "source_col": "industry"},
            {"name": "country", "dtype": "string", "source_col": "country"},
            {"name": "signup_date", "dtype": "dateTime", "source_col": "signup_date", "fmt": "Short Date"},
            {"name": "signup_month_key", "dtype": "int64", "source_col": "signup_month_key", "is_hidden": True, "fmt": "0"},
            {"name": "channel_sk", "dtype": "int64", "source_col": "channel_sk", "is_hidden": True, "fmt": "0"},
            {"name": "initial_plan_sk", "dtype": "int64", "source_col": "initial_plan_sk", "is_hidden": True, "fmt": "0"},
            {"name": "account_seats", "dtype": "int64", "source_col": "account_seats", "fmt": "#,##0"},
            {"name": "initial_is_trial", "dtype": "boolean", "source_col": "initial_is_trial"},
            {"name": "raw_account_churn_flag", "dtype": "boolean", "source_col": "raw_account_churn_flag"},
            {"name": "has_churned_subscription_flag", "dtype": "boolean", "source_col": "has_churned_subscription_flag"},
            {"name": "has_churn_event_flag", "dtype": "boolean", "source_col": "has_churn_event_flag"},
            {"name": "dq_churn_indicator_conflict_flag", "dtype": "boolean", "source_col": "dq_churn_indicator_conflict_flag"},
        ],
    )

    _write_table_tmdl(
        "DimPlan",
        "dim_plan",
        columns=[
            {"name": "plan_sk", "dtype": "int64", "source_col": "plan_sk", "is_key": True, "fmt": "0"},
            {"name": "plan_tier", "dtype": "string", "source_col": "plan_tier", "sort_by": "tier_rank"},
            {"name": "billing_frequency", "dtype": "string", "source_col": "billing_frequency"},
            {"name": "is_trial_plan", "dtype": "boolean", "source_col": "is_trial_plan"},
            {"name": "unit_price_per_seat_usd", "dtype": "decimal", "source_col": "unit_price_per_seat_usd", "fmt": "$#,##0.00"},
            {"name": "tier_rank", "dtype": "int64", "source_col": "tier_rank", "fmt": "0"},
        ],
    )

    _write_table_tmdl(
        "DimChannel",
        "dim_channel",
        columns=[
            {"name": "channel_sk", "dtype": "int64", "source_col": "channel_sk", "is_key": True, "fmt": "0"},
            {"name": "channel_code", "dtype": "string", "source_col": "channel_code"},
            {"name": "channel_group", "dtype": "string", "source_col": "channel_group"},
            {"name": "is_paid_channel", "dtype": "boolean", "source_col": "is_paid_channel"},
        ],
    )

    _write_table_tmdl(
        "FactSubscriptionMonthly",
        "fact_subscription_monthly",
        measures=rev_measures,
        columns=[
            {"name": "sub_month_sk", "dtype": "int64", "source_col": "sub_month_sk", "is_key": True, "is_hidden": True, "fmt": "0"},
            {"name": "snapshot_month_key", "dtype": "int64", "source_col": "snapshot_month_key", "is_hidden": True, "fmt": "0"},
            {"name": "subscription_id", "dtype": "string", "source_col": "subscription_id"},
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_hidden": True, "fmt": "0"},
            {"name": "plan_sk", "dtype": "int64", "source_col": "plan_sk", "is_hidden": True, "fmt": "0"},
            {"name": "channel_sk", "dtype": "int64", "source_col": "channel_sk", "is_hidden": True, "fmt": "0"},
            {"name": "start_date", "dtype": "dateTime", "source_col": "start_date", "fmt": "Short Date"},
            {"name": "end_date", "dtype": "dateTime", "source_col": "end_date", "fmt": "Short Date"},
            {"name": "seats", "dtype": "int64", "source_col": "seats", "fmt": "#,##0"},
            {"name": "contracted_mrr_usd", "dtype": "decimal", "source_col": "contracted_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "mrr_amount_usd", "dtype": "decimal", "source_col": "mrr_amount_usd", "fmt": "$#,##0.00"},
            {"name": "opening_mrr_usd", "dtype": "decimal", "source_col": "opening_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "arr_amount_usd", "dtype": "decimal", "source_col": "arr_amount_usd", "fmt": "$#,##0.00"},
            {"name": "is_trial", "dtype": "boolean", "source_col": "is_trial"},
            {"name": "auto_renew_flag", "dtype": "boolean", "source_col": "auto_renew_flag"},
            {"name": "is_active_at_month_end", "dtype": "boolean", "source_col": "is_active_at_month_end"},
            {"name": "churned_in_month_flag", "dtype": "boolean", "source_col": "churned_in_month_flag"},
            {"name": "dq_conflicting_movement_flag", "dtype": "boolean", "source_col": "dq_conflicting_movement_flag"},
        ],
    )

    _write_table_tmdl(
        "VwAccountMonthlyMRR",
        "vw_account_monthly_mrr",
        measures=acct_measures,
        columns=[
            {"name": "snapshot_month_key", "dtype": "int64", "source_col": "snapshot_month_key", "is_hidden": True, "fmt": "0"},
            {"name": "snapshot_month_end", "dtype": "dateTime", "source_col": "snapshot_month_end", "fmt": "Short Date"},
            {"name": "year_month", "dtype": "string", "source_col": "year_month"},
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_hidden": True, "fmt": "0"},
            {"name": "account_id", "dtype": "string", "source_col": "account_id"},
            {"name": "opening_paid_subs_count", "dtype": "int64", "source_col": "opening_paid_subs_count", "fmt": "0"},
            {"name": "ending_paid_subs_count", "dtype": "int64", "source_col": "ending_paid_subs_count", "fmt": "0"},
            {"name": "cancelled_paid_subs_count", "dtype": "int64", "source_col": "cancelled_paid_subs_count", "fmt": "0"},
            {"name": "opening_mrr_usd", "dtype": "decimal", "source_col": "opening_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "ending_mrr_usd", "dtype": "decimal", "source_col": "ending_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "cancelled_sub_mrr_usd", "dtype": "decimal", "source_col": "cancelled_sub_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "is_opening_paying_account", "dtype": "boolean", "source_col": "is_opening_paying_account"},
            {"name": "is_ending_paying_account", "dtype": "boolean", "source_col": "is_ending_paying_account"},
            {"name": "is_retained_opening_account", "dtype": "boolean", "source_col": "is_retained_opening_account"},
            {"name": "is_account_logo_churn", "dtype": "boolean", "source_col": "is_account_logo_churn"},
            {"name": "is_new_paying_account", "dtype": "boolean", "source_col": "is_new_paying_account"},
            {"name": "is_reactivated_paying_account", "dtype": "boolean", "source_col": "is_reactivated_paying_account"},
            {"name": "new_mrr_usd", "dtype": "decimal", "source_col": "new_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "reactivated_mrr_usd", "dtype": "decimal", "source_col": "reactivated_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "expansion_mrr_usd", "dtype": "decimal", "source_col": "expansion_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "contraction_mrr_usd", "dtype": "decimal", "source_col": "contraction_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "account_churned_mrr_usd", "dtype": "decimal", "source_col": "account_churned_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "account_month_movement_type", "dtype": "string", "source_col": "account_month_movement_type"},
        ],
    )

    _write_table_tmdl(
        "FactSupportTicket",
        "fact_support_ticket",
        measures=ticket_measures,
        columns=[
            {"name": "ticket_sk", "dtype": "int64", "source_col": "ticket_sk", "is_key": True, "is_hidden": True, "fmt": "0"},
            {"name": "ticket_id", "dtype": "string", "source_col": "ticket_id"},
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_hidden": True, "fmt": "0"},
            {"name": "submitted_date_key", "dtype": "int64", "source_col": "submitted_date_key", "is_hidden": True, "fmt": "0"},
            {"name": "closed_date_key", "dtype": "int64", "source_col": "closed_date_key", "is_hidden": True, "fmt": "0"},
            {"name": "submitted_at", "dtype": "dateTime", "source_col": "submitted_at", "fmt": "Short Date"},
            {"name": "closed_at", "dtype": "dateTime", "source_col": "closed_at", "fmt": "General Date"},
            {"name": "priority", "dtype": "string", "source_col": "priority"},
            {"name": "resolution_time_hours", "dtype": "int64", "source_col": "resolution_time_hours", "fmt": "#,##0"},
            {"name": "first_response_time_minutes", "dtype": "int64", "source_col": "first_response_time_minutes", "fmt": "#,##0"},
            {"name": "satisfaction_score", "dtype": "int64", "source_col": "satisfaction_score", "fmt": "0"},
            {"name": "escalation_flag", "dtype": "boolean", "source_col": "escalation_flag"},
        ],
    )

    _write_table_tmdl(
        "FactFeatureUsageDaily",
        "fact_feature_usage_daily",
        measures=usage_measures,
        columns=[
            {"name": "usage_sk", "dtype": "int64", "source_col": "usage_sk", "is_key": True, "is_hidden": True, "fmt": "0"},
            {"name": "source_usage_id", "dtype": "string", "source_col": "source_usage_id"},
            {"name": "subscription_id", "dtype": "string", "source_col": "subscription_id"},
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_hidden": True, "fmt": "0"},
            {"name": "plan_sk", "dtype": "int64", "source_col": "plan_sk", "is_hidden": True, "fmt": "0"},
            {"name": "usage_date_key", "dtype": "int64", "source_col": "usage_date_key", "is_hidden": True, "fmt": "0"},
            {"name": "feature_name", "dtype": "string", "source_col": "feature_name"},
            {"name": "usage_count", "dtype": "int64", "source_col": "usage_count", "fmt": "#,##0"},
            {"name": "usage_duration_secs", "dtype": "int64", "source_col": "usage_duration_secs", "fmt": "#,##0"},
            {"name": "error_count", "dtype": "int64", "source_col": "error_count", "fmt": "#,##0"},
            {"name": "is_beta_feature", "dtype": "boolean", "source_col": "is_beta_feature"},
            {"name": "is_within_sub_window", "dtype": "boolean", "source_col": "is_within_sub_window"},
            {"name": "dq_usage_window_status", "dtype": "string", "source_col": "dq_usage_window_status"},
            {"name": "dq_duplicate_usage_id_flag", "dtype": "boolean", "source_col": "dq_duplicate_usage_id_flag"},
        ],
    )

    _write_table_tmdl(
        "FactChurnEvent",
        "fact_churn_event",
        columns=[
            {"name": "churn_event_sk", "dtype": "int64", "source_col": "churn_event_sk", "is_key": True, "is_hidden": True, "fmt": "0"},
            {"name": "churn_event_id", "dtype": "string", "source_col": "churn_event_id"},
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_hidden": True, "fmt": "0"},
            {"name": "churn_date_key", "dtype": "int64", "source_col": "churn_date_key", "is_hidden": True, "fmt": "0"},
            {"name": "reason_code", "dtype": "string", "source_col": "reason_code"},
            {"name": "refund_amount_usd", "dtype": "decimal", "source_col": "refund_amount_usd", "fmt": "$#,##0.00"},
            {"name": "preceding_upgrade_flag", "dtype": "boolean", "source_col": "preceding_upgrade_flag"},
            {"name": "preceding_downgrade_flag", "dtype": "boolean", "source_col": "preceding_downgrade_flag"},
            {"name": "is_reactivation", "dtype": "boolean", "source_col": "is_reactivation"},
            {"name": "feedback_text", "dtype": "string", "source_col": "feedback_text"},
        ],
    )

    _write_table_tmdl(
        "VwCohortRetentionMatrix",
        "vw_cohort_retention_matrix",
        measures=cohort_measures,
        columns=[
            {"name": "cohort_year_month", "dtype": "string", "source_col": "cohort_year_month"},
            {"name": "months_since_first_paid", "dtype": "int64", "source_col": "months_since_first_paid", "fmt": "0"},
            {"name": "activity_year_month", "dtype": "string", "source_col": "activity_year_month"},
            {"name": "cohort_paying_accounts", "dtype": "int64", "source_col": "cohort_paying_accounts", "fmt": "#,##0"},
            {"name": "retained_paying_accounts", "dtype": "int64", "source_col": "retained_paying_accounts", "fmt": "#,##0"},
            {"name": "logo_retention_pct", "dtype": "double", "source_col": "logo_retention_pct", "fmt": "0.00"},
            {"name": "cohort_initial_mrr_usd", "dtype": "decimal", "source_col": "cohort_initial_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "cohort_mrr_usd", "dtype": "decimal", "source_col": "cohort_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "cohort_nrr_pct", "dtype": "double", "source_col": "cohort_nrr_pct", "fmt": "0.00"},
        ],
    )

    _write_table_tmdl(
        "VwCustomerLifetimeValue",
        "vw_customer_lifetime_value",
        measures=clv_measures,
        columns=[
            {"name": "segment_type", "dtype": "string", "source_col": "segment_type"},
            {"name": "segment_value", "dtype": "string", "source_col": "segment_value"},
            {"name": "latest_paying_accounts", "dtype": "int64", "source_col": "latest_paying_accounts", "fmt": "#,##0"},
            {"name": "latest_mrr_usd", "dtype": "decimal", "source_col": "latest_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "latest_arpc_usd", "dtype": "decimal", "source_col": "latest_arpc_usd", "fmt": "$#,##0.00"},
            {"name": "avg_monthly_logo_churn_pct", "dtype": "double", "source_col": "avg_monthly_logo_churn_pct", "fmt": "0.0000"},
            {"name": "gross_revenue_clv_logo_usd", "dtype": "decimal", "source_col": "gross_revenue_clv_logo_usd", "fmt": "$#,##0.00"},
            {"name": "avg_monthly_sub_churn_pct", "dtype": "double", "source_col": "avg_monthly_sub_churn_pct", "fmt": "0.0000"},
            {"name": "sub_churn_implied_clv_usd", "dtype": "decimal", "source_col": "sub_churn_implied_clv_usd", "fmt": "$#,##0.00"},
            {"name": "avg_realized_cumulative_mrr_usd", "dtype": "decimal", "source_col": "avg_realized_cumulative_mrr_usd", "fmt": "$#,##0.00"},
        ],
    )

    _write_table_tmdl(
        "VwCustomerHealth360",
        "vw_customer_health_360",
        columns=[
            {"name": "customer_sk", "dtype": "int64", "source_col": "customer_sk", "is_key": True, "is_hidden": True, "fmt": "0"},
            {"name": "account_id", "dtype": "string", "source_col": "account_id"},
            {"name": "account_name", "dtype": "string", "source_col": "account_name"},
            {"name": "current_mrr_usd", "dtype": "decimal", "source_col": "current_mrr_usd", "fmt": "$#,##0.00"},
            {"name": "current_arr_usd", "dtype": "decimal", "source_col": "current_arr_usd", "fmt": "$#,##0.00"},
            {"name": "current_active_paid_subs", "dtype": "int64", "source_col": "current_active_paid_subs", "fmt": "#,##0"},
            {"name": "lifetime_churned_paid_subs", "dtype": "int64", "source_col": "lifetime_churned_paid_subs", "fmt": "#,##0"},
            {"name": "total_tickets", "dtype": "int64", "source_col": "total_tickets", "fmt": "#,##0"},
            {"name": "escalated_tickets", "dtype": "int64", "source_col": "escalated_tickets", "fmt": "#,##0"},
            {"name": "avg_resolution_hours", "dtype": "double", "source_col": "avg_resolution_hours", "fmt": "0.00"},
            {"name": "avg_satisfaction_score", "dtype": "double", "source_col": "avg_satisfaction_score", "fmt": "0.00"},
            {"name": "distinct_features_used", "dtype": "int64", "source_col": "distinct_features_used", "fmt": "#,##0"},
            {"name": "total_usage_count", "dtype": "int64", "source_col": "total_usage_count", "fmt": "#,##0"},
            {"name": "total_error_count", "dtype": "int64", "source_col": "total_error_count", "fmt": "#,##0"},
        ],
    )

    # 6. RevOps360.Report (definition.pbir + 5-page report.json)
    pbir = {
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../RevOps360.SemanticModel"}},
    }
    (REP_DIR / "definition.pbir").write_text(json.dumps(pbir, indent=2), encoding="utf-8")

    def _card(name: str, table: str, measure: str, x: int, y: int, w: int = 200, h: int = 110) -> dict:
        cfg = {
            "name": name,
            "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
            "singleVisual": {
                "visualType": "card",
                "projections": {"Values": [{"queryRef": f"{table}.{measure}"}]},
                "prototypeQuery": {
                    "Version": 2,
                    "From": [{"Name": "t", "Entity": table, "Type": 0}],
                    "Select": [{"Measure": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": measure}, "Name": f"{table}.{measure}"}],
                },
            },
        }
        return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg)}

    def _textbox(name: str, text: str, x: int, y: int, w: int, h: int) -> dict:
        cfg = {
            "name": name,
            "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
            "singleVisual": {
                "visualType": "textbox",
                "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": text}]}]}}]},
            },
        }
        return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg)}

    def _xy_visual(
        name: str,
        vtype: str,
        cat_table: str,
        cat_col: str,
        measures_list: list[tuple[str, str]],
        x: int,
        y: int,
        w: int,
        h: int,
        series_table: str | None = None,
        series_col: str | None = None,
    ) -> dict:
        entities = {cat_table: "c"}
        from_list = [{"Name": "c", "Entity": cat_table, "Type": 0}]
        select_list = [
            {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col}, "Name": f"{cat_table}.{cat_col}"}
        ]
        projections = {"Category": [{"queryRef": f"{cat_table}.{cat_col}", "active": True}], "Y": []}
        if series_table and series_col:
            if series_table not in entities:
                entities[series_table] = "s"
                from_list.append({"Name": "s", "Entity": series_table, "Type": 0})
            s_alias = entities[series_table]
            select_list.append(
                {"Column": {"Expression": {"SourceRef": {"Source": s_alias}}, "Property": series_col}, "Name": f"{series_table}.{series_col}"}
            )
            projections["Series"] = [{"queryRef": f"{series_table}.{series_col}"}]

        for idx, (m_tbl, m_name) in enumerate(measures_list):
            if m_tbl not in entities:
                alias = f"m{idx}"
                entities[m_tbl] = alias
                from_list.append({"Name": alias, "Entity": m_tbl, "Type": 0})
            m_alias = entities[m_tbl]
            select_list.append(
                {"Measure": {"Expression": {"SourceRef": {"Source": m_alias}}, "Property": m_name}, "Name": f"{m_tbl}.{m_name}"}
            )
            projections["Y"].append({"queryRef": f"{m_tbl}.{m_name}"})

        cfg = {
            "name": name,
            "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
            "singleVisual": {
                "visualType": vtype,
                "projections": projections,
                "prototypeQuery": {"Version": 2, "From": from_list, "Select": select_list},
            },
        }
        return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg)}

    sections = [
        {
            "name": "Page1ExecutiveOverview",
            "displayName": "Executive Overview",
            "ordinal": 0,
            "width": 1280,
            "height": 720,
            "visualContainers": [
                _textbox("p1_header", "RevOps360 — Executive Overview (Synthetic RavenStack Dataset, 2023-01 to 2024-12)", 20, 12, 1240, 40),
                _card("p1_mrr", "FactSubscriptionMonthly", "MRR", 20, 64, 195, 100),
                _card("p1_arr", "FactSubscriptionMonthly", "ARR", 225, 64, 195, 100),
                _card("p1_growth", "FactSubscriptionMonthly", "MoM MRR Growth %", 430, 64, 195, 100),
                _card("p1_nrr", "VwAccountMonthlyMRR", "NRR %", 635, 64, 195, 100),
                _card("p1_grr", "VwAccountMonthlyMRR", "GRR %", 840, 64, 195, 100),
                _card("p1_accts", "VwAccountMonthlyMRR", "Active Paying Customers", 1045, 64, 215, 100),
                _xy_visual("p1_rev_trend", "lineChart", "DimDate", "year_month", [("FactSubscriptionMonthly", "MRR")], 20, 180, 610, 250),
                _xy_visual("p1_rev_plan", "clusteredBarChart", "DimPlan", "plan_tier", [("FactSubscriptionMonthly", "Revenue by Plan")], 650, 180, 610, 250),
                _xy_visual("p1_rev_reg", "clusteredBarChart", "DimCustomer", "country", [("FactSubscriptionMonthly", "Revenue by Region")], 20, 445, 610, 255),
                _xy_visual("p1_mrr_mov", "clusteredColumnChart", "DimDate", "year_month", [("VwAccountMonthlyMRR", "New MRR"), ("VwAccountMonthlyMRR", "Expansion MRR"), ("VwAccountMonthlyMRR", "Contraction MRR"), ("VwAccountMonthlyMRR", "Churned MRR")], 650, 445, 610, 255),
            ],
        },
        {
            "name": "Page2RevenueIntelligence",
            "displayName": "Revenue Intelligence",
            "ordinal": 1,
            "width": 1280,
            "height": 720,
            "visualContainers": [
                _textbox("p2_header", "RevOps360 — Revenue Intelligence (Recurring MRR/ARR Only; Invoiced Cash Revenue Pending SRC-006)", 20, 12, 1240, 40),
                _card("p2_new", "VwAccountMonthlyMRR", "New MRR", 20, 64, 240, 95),
                _card("p2_exp", "VwAccountMonthlyMRR", "Expansion MRR", 270, 64, 240, 95),
                _card("p2_con", "VwAccountMonthlyMRR", "Contraction MRR", 520, 64, 240, 95),
                _card("p2_chu", "VwAccountMonthlyMRR", "Churned MRR", 770, 64, 240, 95),
                _card("p2_arpc", "VwAccountMonthlyMRR", "ARPC", 1020, 64, 240, 95),
                _xy_visual("p2_mrr_arr", "lineChart", "DimDate", "year_month", [("FactSubscriptionMonthly", "MRR"), ("FactSubscriptionMonthly", "ARR")], 20, 175, 610, 255),
                _xy_visual("p2_wf", "waterfallChart", "DimDate", "year_month", [("VwAccountMonthlyMRR", "Net New MRR")], 650, 175, 610, 255),
                _xy_visual("p2_plan_bf", "clusteredColumnChart", "DimPlan", "plan_tier", [("FactSubscriptionMonthly", "Revenue by Plan")], 20, 445, 400, 255, "DimPlan", "billing_frequency"),
                _xy_visual("p2_region", "clusteredBarChart", "DimCustomer", "country", [("FactSubscriptionMonthly", "Revenue by Region")], 435, 445, 400, 255),
                _xy_visual("p2_growth_cmp", "lineClusteredColumnComboChart", "DimDate", "year_month", [("VwAccountMonthlyMRR", "Net New MRR"), ("FactSubscriptionMonthly", "MoM MRR Growth %")], 850, 445, 410, 255),
            ],
        },
        {
            "name": "Page3CustomerIntelligence",
            "displayName": "Customer Intelligence",
            "ordinal": 2,
            "width": 1280,
            "height": 720,
            "visualContainers": [
                _textbox("p3_header", "RevOps360 — Customer Intelligence (Logo Churn vs. Subscription Churn Separated; Gross Margin % TBD)", 20, 12, 1240, 40),
                _card("p3_active", "VwAccountMonthlyMRR", "Active Paying Customers", 20, 64, 240, 95),
                _card("p3_new", "VwAccountMonthlyMRR", "New Customers", 270, 64, 240, 95),
                _card("p3_ret", "VwAccountMonthlyMRR", "Customer Retention %", 520, 64, 240, 95),
                _card("p3_lchurn", "VwAccountMonthlyMRR", "Account Logo Churn %", 770, 64, 240, 95),
                _card("p3_schurn", "FactSubscriptionMonthly", "Subscription Churn %", 1020, 64, 240, 95),
                _xy_visual("p3_acq", "clusteredColumnChart", "DimDate", "year_month", [("DimCustomer", "Customer Acquisition Trend"), ("VwAccountMonthlyMRR", "New Customers")], 20, 175, 610, 255),
                _xy_visual("p3_churn_cmp", "lineChart", "DimDate", "year_month", [("VwAccountMonthlyMRR", "Customer Retention %"), ("VwAccountMonthlyMRR", "Account Logo Churn %"), ("FactSubscriptionMonthly", "Subscription Churn %")], 650, 175, 610, 255),
                _xy_visual("p3_seg", "clusteredBarChart", "DimCustomer", "industry", [("VwAccountMonthlyMRR", "Active Paying Customers"), ("FactSubscriptionMonthly", "MRR")], 20, 445, 400, 255),
                _xy_visual("p3_cohort", "matrix", "VwCohortRetentionMatrix", "cohort_year_month", [("VwCohortRetentionMatrix", "Cohort Net Dollar Retention %")], 435, 445, 420, 255, "VwCohortRetentionMatrix", "months_since_first_paid"),
                _xy_visual("p3_clv", "tableEx", "VwCustomerLifetimeValue", "segment_value", [("VwCustomerLifetimeValue", "Gross Revenue CLV (Segment Table)"), ("VwCustomerLifetimeValue", "Sub-Churn Implied Gross Revenue CLV")], 870, 445, 390, 255),
            ],
        },
        {
            "name": "Page4ProductSupport",
            "displayName": "Product & Support Intelligence",
            "ordinal": 3,
            "width": 1280,
            "height": 720,
            "visualContainers": [
                _textbox("p4_header", "RevOps360 — Product & Support Intelligence (DQ-002 & DQ-005 Caveats Apply; See Page 5)", 20, 12, 1240, 40),
                _card("p4_tkt", "FactSupportTicket", "Support Ticket Volume", 20, 64, 240, 95),
                _card("p4_res", "FactSupportTicket", "Average Resolution Time", 270, 64, 240, 95),
                _card("p4_csat", "FactSupportTicket", "Average Satisfaction Score", 520, 64, 240, 95),
                _card("p4_csat_cov", "FactSupportTicket", "CSAT Response Rate %", 770, 64, 240, 95),
                _card("p4_usage", "FactFeatureUsageDaily", "Feature Usage Volume", 1020, 64, 240, 95),
                _xy_visual("p4_usage_trend", "lineChart", "DimDate", "year_month", [("FactFeatureUsageDaily", "Feature Usage Volume")], 20, 175, 610, 255),
                _xy_visual("p4_feat_adopt", "clusteredBarChart", "FactFeatureUsageDaily", "feature_name", [("FactFeatureUsageDaily", "Feature Usage Volume"), ("FactFeatureUsageDaily", "Feature Error Rate per 100 Uses")], 650, 175, 610, 255),
                _xy_visual("p4_tkt_trend", "clusteredColumnChart", "DimDate", "year_month", [("FactSupportTicket", "Support Ticket Volume")], 20, 445, 400, 255, "FactSupportTicket", "priority"),
                _xy_visual("p4_res_pri", "clusteredBarChart", "FactSupportTicket", "priority", [("FactSupportTicket", "Average Resolution Time"), ("FactSupportTicket", "Average Satisfaction Score")], 435, 445, 400, 255),
                _xy_visual("p4_health360", "tableEx", "DimCustomer", "account_id", [("FactSubscriptionMonthly", "MRR"), ("FactSupportTicket", "Support Ticket Volume"), ("FactFeatureUsageDaily", "Feature Usage Volume")], 850, 445, 410, 255),
            ],
        },
        {
            "name": "Page5DataQualityLimitations",
            "displayName": "Data Quality & Limitations",
            "ordinal": 4,
            "width": 1280,
            "height": 720,
            "visualContainers": [
                _textbox(
                    "p5_banner",
                    "SYNTHETIC DATA DISCLAIMER & KNOWN LIMITATIONS: Dataset is the synthetic RavenStack SaaS corpus (2023-01 to 2024-12). "
                    "Pending sources (SRC-006 Invoices, SRC-008 Marketing Campaigns, SRC-009 Sales Opportunities) are NOT loaded; "
                    "CAC, Campaign ROI, Sales Conversion, Win Rate, and Invoiced Revenue are intentionally excluded. Gross Margin % is TBD (100% Gross Revenue CLV).",
                    20, 12, 1240, 75,
                ),
                _card("p5_dq003", "DimCustomer", "DQ Conflicting Churn Accounts", 20, 105, 240, 110),
                _card("p5_dq002", "FactFeatureUsageDaily", "DQ Out-of-Window Usage Events", 270, 105, 240, 110),
                _card("p5_dq001", "FactFeatureUsageDaily", "DQ Duplicate Usage ID Rows", 520, 105, 240, 110),
                _card("p5_dq005", "FactSupportTicket", "DQ Null CSAT Tickets", 770, 105, 240, 110),
                _card("p5_tkt_pre", "FactSupportTicket", "DQ Tickets Before Account Signup", 1020, 105, 240, 110),
                _card("p5_dq004", "FactSubscriptionMonthly", "DQ Simultaneous Upgrade-Downgrade Sub-Months", 20, 230, 300, 110),
                _textbox(
                    "p5_notes",
                    "Key Audit Findings:\n"
                    "1. DQ-003 Conflicting Churn Indicators: 400 / 500 accounts disagree across accounts.churn_flag (110), subscriptions.churn_flag (312 accounts), and churn_events (352 accounts).\n"
                    "2. Pre-Signup Support Tickets: 1,077 / 2,000 (53.85%) support tickets have submitted_at < account.signup_date.\n"
                    "3. DQ-002 Out-of-Window Telemetry: 19,432 / 25,000 (77.73%) feature usage events fall outside subscription [start_date, end_date].\n"
                    "4. DQ-005 Missing CSAT: 825 / 2,000 (41.25%) support tickets have NULL satisfaction_score; non-null ratings span 3-5 only.\n"
                    "5. Pending Sources: Invoices (SRC-006), Marketing Campaigns (SRC-008), and Sales Opportunities (SRC-009) are pending.",
                    20, 360, 1240, 330,
                ),
            ],
        },
    ]

    report_json = {
        "id": 0,
        "config": json.dumps({"version": "5.55", "themeCollection": {"baseTheme": {"name": "CY24SU10", "version": "5.55", "type": 2}}}),
        "layoutOptimization": 0,
        "sections": sections,
    }
    (REP_DIR / "report.json").write_text(json.dumps(report_json, indent=2), encoding="utf-8")
    return {"tables": len(table_names), "relationships": len(rels), "pages": len(sections)}


if __name__ == "__main__":
    summary = build_pbip()
    print("Generated Power BI Project (.pbip):", summary)
