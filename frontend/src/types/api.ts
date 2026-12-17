export interface PaginationMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  pagination: PaginationMeta;
  data_classification: string;
  note?: string | null;
}

export interface DateFilter {
  start_date?: string;
  end_date?: string;
}

export interface HealthStatusResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  data_classification: string;
}

export interface DatabaseHealthResponse {
  status: string;
  database_connected: boolean;
  database_name: string;
  marts_view_count: number;
  marts_table_count: number;
}

export interface ExecutiveTrendPoint {
  snapshot_month_end: string;
  year_quarter: string;
  year_month: string;
  active_paying_accounts: number;
  active_paid_subscriptions: number;
  active_trial_subscriptions: number;
  mrr_usd: number;
  arr_usd: number;
  arpc_usd: number | null;
  net_new_mrr_usd: number;
  mom_mrr_growth_pct: number | null;
  new_mrr_usd: number;
  expansion_mrr_usd: number;
  reactivated_mrr_usd: number;
  contraction_mrr_usd: number;
  account_churned_mrr_usd: number;
  cancelled_sub_mrr_usd: number;
  opening_paying_accounts: number;
  churned_paying_accounts: number;
  customer_churn_rate_pct: number | null;
  customer_retention_rate_pct: number | null;
  subscription_churn_rate_pct: number | null;
  nrr_pct: number | null;
  grr_pct: number | null;
}

export interface ExecutiveOverviewResponse {
  as_of_month: string | null;
  snapshot_kpis: ExecutiveTrendPoint | null;
  period_totals: Record<string, number>;
  pending_kpis: string[];
  data_classification: string;
  disclaimer: string;
}

export interface ExploratoryForecastPoint {
  year_month: string;
  horizon_step: number;
  selected_model: string;
  forecast_mrr_usd: number;
  pi80_lower_usd: number;
  pi80_upper_usd: number;
  pi95_lower_usd: number;
  pi95_upper_usd: number;
  is_synthetic_data: boolean;
}

export interface ExecutiveTrendsResponse {
  items: ExecutiveTrendPoint[];
  count: number;
  exploratory_forecast_note: string;
  three_month_exploratory_forecast: ExploratoryForecastPoint[];
  data_classification: string;
}

export interface MrrPoint {
  snapshot_month_end: string;
  year_month: string;
  active_paying_accounts: number;
  active_paid_subscriptions: number;
  active_trial_subscriptions: number;
  active_paid_seats: number;
  mrr_usd: number;
  arr_usd: number;
  arpc_usd: number | null;
}

export interface RevenueGrowthPoint {
  snapshot_month_end: string;
  year_quarter: string;
  year_month: string;
  opening_mrr_usd: number | null;
  ending_mrr_usd: number;
  net_new_mrr_usd: number;
  mom_mrr_growth_pct: number | null;
  rolling_3m_avg_growth_pct: number | null;
  arr_usd: number;
  mom_net_new_arr_usd: number;
  qoq_arr_growth_pct: number | null;
  yoy_arr_growth_pct: number | null;
}

export interface PlanRevenueItem {
  snapshot_month_end: string;
  year_month: string;
  plan_tier: string;
  billing_frequency: string;
  active_paying_accounts: number;
  active_paid_subscriptions: number;
  active_trial_subscriptions: number;
  churned_paid_subscriptions: number;
  active_paid_seats: number;
  mrr_usd: number;
  arr_usd: number;
  mrr_share_pct: number | null;
}

export interface RegionRevenueItem {
  snapshot_month_end: string;
  year_month: string;
  country: string;
  active_paying_accounts: number;
  active_paid_subscriptions: number;
  active_paid_seats: number;
  mrr_usd: number;
  arr_usd: number;
  arpc_usd: number | null;
  mrr_share_pct: number | null;
}

export interface RevenueMovementItem {
  snapshot_month_end: string;
  year_month: string;
  opening_mrr_usd: number;
  new_mrr_usd: number;
  reactivated_mrr_usd: number;
  expansion_mrr_usd: number;
  contraction_mrr_usd: number;
  account_churned_mrr_usd: number;
  cancelled_sub_mrr_usd: number;
  ending_mrr_usd: number;
  net_new_mrr_usd: number;
}

export interface ClvSegmentItem {
  segment_type: string;
  segment_value: string;
  latest_paying_accounts: number;
  latest_mrr_usd: number;
  latest_arpc_usd: number | null;
  avg_monthly_logo_churn_pct: number | null;
  gross_revenue_clv_logo_usd: number | null;
  avg_monthly_sub_churn_pct: number | null;
  sub_churn_implied_clv_usd: number | null;
  avg_realized_cumulative_mrr_usd: number | null;
}

export interface CustomerSummaryResponse {
  total_accounts: number;
  active_paying_accounts: number;
  total_current_mrr_usd: number;
  mean_mrr_per_account_usd: number;
  median_mrr_per_account_usd: number;
  accounts_with_churned_subscription: number;
  accounts_with_churn_event: number;
  accounts_with_dq003_conflict: number;
  clv_segments: ClvSegmentItem[];
  clv_disclaimer: string;
  data_classification: string;
}

export interface CustomerAcquisitionItem {
  snapshot_month_end: string;
  year_month: string;
  channel_code: string;
  channel_group: string;
  total_signups: number;
  trial_signups: number;
  trial_signups_converted_to_paid: number;
  trial_to_paid_proxy_pct: number | null;
  new_paying_accounts: number;
  new_paid_mrr_usd: number;
}

export interface CustomerSegmentItem {
  industry: string;
  country: string;
  initial_plan_tier: string;
  channel_code: string;
  total_accounts: number;
  active_paying_accounts: number;
  total_active_paid_seats: number;
  total_current_mrr_usd: number;
  arpc_usd: number | null;
  raw_account_churn_flagged: number;
  accounts_with_churned_sub: number;
  accounts_with_churn_event: number;
}

export interface CustomerHealthItem {
  customer_sk: number;
  account_id: string;
  account_name: string;
  industry: string;
  country: string;
  signup_date: string;
  channel_code: string;
  current_mrr_usd: number;
  current_arr_usd: number;
  current_active_paid_subs: number;
  lifetime_subscriptions: number;
  lifetime_churned_paid_subs: number;
  raw_account_churn_flag: boolean;
  has_churned_subscription_flag: boolean;
  has_churn_event_flag: boolean;
  dq_churn_indicator_conflict_flag: boolean;
  total_tickets: number;
  escalated_tickets: number;
  avg_resolution_hours: number | null;
  avg_satisfaction_score: number | null;
  distinct_features_used: number;
  total_usage_count: number;
  total_error_count: number;
  heuristic_risk_score: number | null;
  risk_tier: 'High' | 'Medium' | 'Low' | null;
  top_risk_drivers: string | null;
  score_type: string;
  is_calibrated_probability: boolean;
}

export interface RetentionOverviewItem {
  snapshot_month_end: string;
  year_quarter: string;
  year_month: string;
  opening_paying_accounts: number;
  retained_opening_accounts: number;
  opening_mrr_usd: number;
  cohort_expansion_mrr_usd: number;
  cohort_contraction_mrr_usd: number;
  cohort_churned_mrr_usd: number;
  customer_retention_rate_pct: number | null;
  subscription_retention_rate_pct: number | null;
  nrr_pct: number | null;
  grr_pct: number | null;
}

export interface CohortRetentionItem {
  cohort_year_month: string;
  months_since_first_paid: number;
  activity_year_month: string;
  cohort_paying_accounts: number;
  retained_paying_accounts: number;
  logo_retention_pct: number | null;
  cohort_initial_mrr_usd: number;
  cohort_mrr_usd: number;
  cohort_nrr_pct: number | null;
}

export interface ChurnMonthlyItem {
  snapshot_month_end: string;
  year_month: string;
  opening_paying_accounts: number;
  churned_paying_accounts: number;
  customer_churn_rate_pct: number | null;
  opening_accounts_with_sub_churn: number;
  opening_paid_subscriptions: number;
  churned_from_opening_paid_subs: number;
  total_churned_paid_subs: number;
  subscription_churn_rate_pct: number | null;
  churn_events_logged: number;
  accounts_with_churn_event: number;
  refund_amount_usd: number;
}

export interface ChurnReasonSummary {
  reason_code: string;
  churn_event_count: number;
  distinct_accounts: number;
  total_refund_usd: number;
  missing_feedback_count: number;
}

export interface ChurnResponse {
  monthly_churn: ChurnMonthlyItem[];
  churn_reasons: ChurnReasonSummary[];
  churn_definition_note: string;
  pagination: PaginationMeta;
  data_classification: string;
}

export interface SupportTicketItem {
  year_month: string;
  priority: string;
  total_tickets: number;
  distinct_accounts: number;
  escalated_tickets: number;
  escalation_rate_pct: number | null;
  avg_first_response_minutes: number | null;
  avg_resolution_hours: number | null;
  csat_rated_tickets: number;
  csat_response_rate_pct: number | null;
  avg_satisfaction_score: number | null;
}

export interface FeatureUsageItem {
  feature_name: string;
  is_beta_feature: boolean;
  total_usage_events: number;
  in_window_events: number;
  out_of_window_events: number;
  dq001_colliding_usage_id_rows: number;
  distinct_accounts: number;
  distinct_subscriptions: number;
  total_usage_count: number;
  avg_usage_count_per_event: number | null;
  total_usage_hours: number | null;
  total_error_count: number;
  error_rate_per_100_uses: number | null;
}

export interface DataQualitySummaryResponse {
  data_classification: string;
  source_dataset: string;
  date_coverage: string;
  total_records_by_table: Record<string, number>;
  dq_metrics: Record<string, number>;
  churn_modeling_gate: string;
  pending_sources: Array<{ source_id: string; entity: string; status: string }>;
  limitations_summary: string[];
}

export interface DataQualityIssueItem {
  issue_id: string;
  severity: string;
  affected_table: string;
  affected_count: number;
  description: string;
  remediation: string;
  status: string;
}
