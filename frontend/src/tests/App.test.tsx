import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { AppRoutes } from '../app/App';

vi.mock('../services/executive', () => ({
  fetchApiHealth: vi.fn(),
  fetchDatabaseHealth: vi.fn(),
  fetchExecutiveOverview: vi.fn(),
  fetchExecutiveTrends: vi.fn(),
}));
vi.mock('../services/revenue', () => ({
  fetchRevenueMrr: vi.fn(),
  fetchRevenueGrowth: vi.fn(),
  fetchRevenueByPlan: vi.fn(),
  fetchRevenueByRegion: vi.fn(),
  fetchRevenueMovements: vi.fn(),
}));
vi.mock('../services/customers', () => ({
  fetchCustomerSummary: vi.fn(),
  fetchCustomerAcquisition: vi.fn(),
  fetchCustomerSegments: vi.fn(),
  fetchCustomerHealth: vi.fn(),
}));
vi.mock('../services/retention', () => ({
  fetchRetentionOverview: vi.fn(),
  fetchRetentionCohorts: vi.fn(),
  fetchRetentionChurn: vi.fn(),
}));
vi.mock('../services/operations', () => ({
  fetchSupportMetrics: vi.fn(),
  fetchFeatureUsage: vi.fn(),
}));
vi.mock('../services/dataQuality', () => ({
  fetchDataQualitySummary: vi.fn(),
  fetchDataQualityIssues: vi.fn(),
}));

import * as execSvc from '../services/executive';
import * as revSvc from '../services/revenue';
import * as custSvc from '../services/customers';
import * as retSvc from '../services/retention';
import * as opsSvc from '../services/operations';
import * as dqSvc from '../services/dataQuality';

function renderAt(route: string) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

beforeEach(() => {
  vi.clearAllMocks();

  vi.mocked(execSvc.fetchDatabaseHealth).mockResolvedValue({
    status: 'ok',
    database_connected: true,
    database_name: 'revops360',
    marts_view_count: 19,
    marts_table_count: 11,
  });

  vi.mocked(execSvc.fetchExecutiveOverview).mockResolvedValue({
    as_of_month: '2024-12',
    snapshot_kpis: {
      snapshot_month_end: '2024-12-31',
      year_quarter: '2024-Q4',
      year_month: '2024-12',
      active_paying_accounts: 432,
      active_paid_subscriptions: 1200,
      active_trial_subscriptions: 50,
      mrr_usd: 2500000,
      arr_usd: 30000000,
      arpc_usd: 5787.04,
      net_new_mrr_usd: 150000,
      mom_mrr_growth_pct: 6.38,
      new_mrr_usd: 80000,
      expansion_mrr_usd: 90000,
      reactivated_mrr_usd: 0,
      contraction_mrr_usd: 20000,
      account_churned_mrr_usd: 0,
      cancelled_sub_mrr_usd: 15000,
      opening_paying_accounts: 410,
      churned_paying_accounts: 0,
      customer_churn_rate_pct: 0,
      customer_retention_rate_pct: 100,
      subscription_churn_rate_pct: 2.1,
      nrr_pct: 108.5,
      grr_pct: 97.2,
    },
    period_totals: { total_new_mrr_usd: 80000, total_expansion_mrr_usd: 90000 },
    pending_kpis: ['CAC — Pending SRC-008'],
    data_classification: 'synthetic',
    disclaimer: 'Synthetic test dataset notice.',
  });

  vi.mocked(execSvc.fetchExecutiveTrends).mockResolvedValue({
    items: [],
    count: 0,
    exploratory_forecast_note: 'Synthetic',
    three_month_exploratory_forecast: [],
    data_classification: 'synthetic',
  });

  vi.mocked(revSvc.fetchRevenueByPlan).mockResolvedValue({
    items: [],
    pagination: { page: 1, page_size: 200, total: 0, total_pages: 0 },
    data_classification: 'synthetic',
  });
  vi.mocked(revSvc.fetchRevenueByRegion).mockResolvedValue({
    items: [],
    pagination: { page: 1, page_size: 200, total: 0, total_pages: 0 },
    data_classification: 'synthetic',
  });
  vi.mocked(revSvc.fetchRevenueMrr).mockResolvedValue({
    items: [
      {
        snapshot_month_end: '2024-12-31',
        year_month: '2024-12',
        active_paying_accounts: 432,
        active_paid_subscriptions: 1200,
        active_trial_subscriptions: 50,
        active_paid_seats: 9000,
        mrr_usd: 2500000,
        arr_usd: 30000000,
        arpc_usd: 5787.04,
      },
    ],
    pagination: { page: 1, page_size: 200, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });
  vi.mocked(revSvc.fetchRevenueGrowth).mockResolvedValue({
    items: [],
    pagination: { page: 1, page_size: 200, total: 0, total_pages: 0 },
    data_classification: 'synthetic',
  });
  vi.mocked(revSvc.fetchRevenueMovements).mockResolvedValue({
    items: [
      {
        snapshot_month_end: '2024-12-31',
        year_month: '2024-12',
        opening_mrr_usd: 2350000,
        new_mrr_usd: 80000,
        reactivated_mrr_usd: 0,
        expansion_mrr_usd: 90000,
        contraction_mrr_usd: 20000,
        account_churned_mrr_usd: 0,
        cancelled_sub_mrr_usd: 15000,
        ending_mrr_usd: 2500000,
        net_new_mrr_usd: 150000,
      },
    ],
    pagination: { page: 1, page_size: 200, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });

  vi.mocked(custSvc.fetchCustomerSummary).mockResolvedValue({
    total_accounts: 500,
    active_paying_accounts: 500,
    total_current_mrr_usd: 2500000,
    mean_mrr_per_account_usd: 5000,
    median_mrr_per_account_usd: 4200,
    accounts_with_churned_subscription: 312,
    accounts_with_churn_event: 352,
    accounts_with_dq003_conflict: 400,
    clv_segments: [
      {
        segment_type: 'Overall',
        segment_value: 'All Accounts',
        latest_paying_accounts: 500,
        latest_mrr_usd: 2500000,
        latest_arpc_usd: 5000,
        avg_monthly_logo_churn_pct: 0.05,
        gross_revenue_clv_logo_usd: 10000000,
        avg_monthly_sub_churn_pct: 2.0,
        sub_churn_implied_clv_usd: 250000,
        avg_realized_cumulative_mrr_usd: 90000,
      },
    ],
    clv_disclaimer: 'Gross Margin TBD (100% Gross Revenue CLV).',
    data_classification: 'synthetic',
  });
  vi.mocked(custSvc.fetchCustomerAcquisition).mockResolvedValue({
    items: [],
    pagination: { page: 1, page_size: 200, total: 0, total_pages: 0 },
    data_classification: 'synthetic',
  });
  vi.mocked(custSvc.fetchCustomerSegments).mockResolvedValue({
    items: [],
    pagination: { page: 1, page_size: 200, total: 0, total_pages: 0 },
    data_classification: 'synthetic',
  });
  vi.mocked(custSvc.fetchCustomerHealth).mockResolvedValue({
    items: [
      {
        customer_sk: 1,
        account_id: 'A-100001',
        account_name: 'Company_1',
        industry: 'FinTech',
        country: 'US',
        signup_date: '2024-01-01',
        channel_code: 'organic',
        current_mrr_usd: 4500,
        current_arr_usd: 54000,
        current_active_paid_subs: 3,
        lifetime_subscriptions: 4,
        lifetime_churned_paid_subs: 1,
        raw_account_churn_flag: false,
        has_churned_subscription_flag: true,
        has_churn_event_flag: false,
        dq_churn_indicator_conflict_flag: true,
        total_tickets: 2,
        escalated_tickets: 0,
        avg_resolution_hours: 20,
        avg_satisfaction_score: 4.5,
        distinct_features_used: 15,
        total_usage_count: 100,
        total_error_count: 1,
        heuristic_risk_score: 44.5,
        risk_tier: 'High',
        top_risk_drivers: 'support_friction(12.0)',
        score_type: 'heuristic_explainable_index',
        is_calibrated_probability: false,
      },
    ],
    pagination: { page: 1, page_size: 15, total: 30, total_pages: 2 },
    data_classification: 'synthetic',
  });

  vi.mocked(retSvc.fetchRetentionOverview).mockResolvedValue({
    items: [
      {
        snapshot_month_end: '2024-12-31',
        year_quarter: '2024-Q4',
        year_month: '2024-12',
        opening_paying_accounts: 474,
        retained_opening_accounts: 474,
        opening_mrr_usd: 2350000,
        cohort_expansion_mrr_usd: 90000,
        cohort_contraction_mrr_usd: 20000,
        cohort_churned_mrr_usd: 0,
        customer_retention_rate_pct: 100,
        subscription_retention_rate_pct: 97.51,
        nrr_pct: 114.21,
        grr_pct: 98.07,
      },
    ],
    pagination: { page: 1, page_size: 200, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });
  vi.mocked(retSvc.fetchRetentionCohorts).mockResolvedValue({
    items: [],
    pagination: { page: 1, page_size: 200, total: 0, total_pages: 0 },
    data_classification: 'synthetic',
  });
  vi.mocked(retSvc.fetchRetentionChurn).mockResolvedValue({
    monthly_churn: [
      {
        snapshot_month_end: '2024-12-31',
        year_month: '2024-12',
        opening_paying_accounts: 474,
        churned_paying_accounts: 0,
        customer_churn_rate_pct: 0,
        opening_accounts_with_sub_churn: 137,
        opening_paid_subscriptions: 3174,
        churned_from_opening_paid_subs: 79,
        total_churned_paid_subs: 167,
        subscription_churn_rate_pct: 2.49,
        churn_events_logged: 30,
        accounts_with_churn_event: 28,
        refund_amount_usd: 200,
      },
    ],
    churn_reasons: [],
    churn_definition_note: 'Account churn separated from subscription churn.',
    pagination: { page: 1, page_size: 200, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });

  vi.mocked(opsSvc.fetchSupportMetrics).mockResolvedValue({
    items: [
      {
        year_month: '2024-12',
        priority: 'urgent',
        total_tickets: 100,
        distinct_accounts: 80,
        escalated_tickets: 5,
        escalation_rate_pct: 5,
        avg_first_response_minutes: 75,
        avg_resolution_hours: 35.86,
        csat_rated_tickets: 58,
        csat_response_rate_pct: 58,
        avg_satisfaction_score: 3.98,
      },
    ],
    pagination: { page: 1, page_size: 200, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });
  vi.mocked(opsSvc.fetchFeatureUsage).mockResolvedValue({
    items: [
      {
        feature_name: 'feature_1',
        is_beta_feature: false,
        total_usage_events: 600,
        in_window_events: 150,
        out_of_window_events: 450,
        dq001_colliding_usage_id_rows: 2,
        distinct_accounts: 300,
        distinct_subscriptions: 500,
        total_usage_count: 6000,
        avg_usage_count_per_event: 10,
        total_usage_hours: 500,
        total_error_count: 30,
        error_rate_per_100_uses: 0.5,
      },
    ],
    pagination: { page: 1, page_size: 100, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });

  vi.mocked(dqSvc.fetchDataQualitySummary).mockResolvedValue({
    data_classification: 'synthetic',
    source_dataset: 'RavenStack',
    date_coverage: '2023-01-01 to 2024-12-31',
    total_records_by_table: { 'raw.ravenstack_accounts': 500 },
    dq_metrics: {
      dq001_colliding_usage_id_rows: 42,
      dq002_out_of_window_usage_rows: 19432,
      dq003_conflicting_churn_accounts: 400,
      dq004_conflicting_upgrade_downgrade_subs: 23,
      dq005_null_csat_tickets: 825,
      dq006_null_feedback_churn_events: 148,
      dq007_invalid_pricing_or_arr_rows: 0,
      dq008_tickets_before_signup: 1077,
    },
    churn_modeling_gate: 'REJECT_SUPERVISED_CLASSIFIER',
    pending_sources: [{ source_id: 'SRC-006', entity: 'Invoices', status: 'Pending' }],
    limitations_summary: ['Synthetic dataset only.'],
  });
  vi.mocked(dqSvc.fetchDataQualityIssues).mockResolvedValue({
    items: [
      {
        issue_id: 'DQ-003',
        severity: 'critical',
        affected_table: 'marts.dim_customer',
        affected_count: 400,
        description: 'Conflicting churn indicators.',
        remediation: 'Separated logo vs subscription churn.',
        status: 'flagged_reconciled',
      },
    ],
    pagination: { page: 1, page_size: 20, total: 1, total_pages: 1 },
    data_classification: 'synthetic',
  });
});

describe('RevOps360 Dashboard Integration Tests', () => {
  it('renders Executive Overview KPIs strictly from API responses', async () => {
    renderAt('/');
    expect(screen.getByRole('status', { name: /loading analytics data/i })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('$2.50M')).toBeInTheDocument();
    });
    expect(screen.getByText('$30.00M')).toBeInTheDocument();
    expect(screen.getByText('6.38%')).toBeInTheDocument();
    expect(screen.getAllByText('108.50%').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('97.20%').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('432').length).toBeGreaterThanOrEqual(1);
  });

  it('displays error banner when API request fails and supports empty state', async () => {
    vi.mocked(execSvc.fetchExecutiveOverview).mockRejectedValueOnce(new Error('Backend down'));
    renderAt('/');

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
    expect(screen.getByText(/Analytics Request Failed/i)).toBeInTheDocument();

    // Empty state check
    vi.mocked(execSvc.fetchExecutiveOverview).mockResolvedValueOnce({
      as_of_month: null,
      snapshot_kpis: null,
      period_totals: {},
      pending_kpis: [],
      data_classification: 'synthetic',
      disclaimer: 'Synthetic notice',
    });
    await userEvent.click(screen.getByRole('button', { name: /Retry/i }));
    await waitFor(() => {
      expect(screen.getByText(/No executive KPI snapshots/i)).toBeInTheDocument();
    });
  });

  it('triggers server-side API filtering on Revenue Intelligence', async () => {
    const user = userEvent.setup();
    renderAt('/revenue');

    await waitFor(() => {
      expect(revSvc.fetchRevenueMrr).toHaveBeenCalled();
    });

    await user.selectOptions(screen.getByLabelText(/Plan Tier/i), 'Enterprise');
    await waitFor(() => {
      expect(revSvc.fetchRevenueMrr).toHaveBeenLastCalledWith(
        expect.objectContaining({ plan: 'Enterprise' })
      );
    });
  });

  it('supports pagination and displays uncalibrated heuristic disclaimer on Customer Intelligence', async () => {
    const user = userEvent.setup();
    renderAt('/customers');

    await waitFor(() => {
      expect(screen.getByText('A-100001')).toBeInTheDocument();
    });
    expect(screen.getByText(/is_calibrated_probability = false/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Next/i }));
    await waitFor(() => {
      expect(custSvc.fetchCustomerHealth).toHaveBeenLastCalledWith(
        expect.objectContaining({ page: 2, page_size: 15 })
      );
    });
  });

  it('separates Account Logo Churn from Subscription Churn on Retention Analytics', async () => {
    renderAt('/retention');
    await waitFor(() => {
      expect(screen.getByText('Account Logo Churn %')).toBeInTheDocument();
    });
    expect(screen.getByText('Subscription Churn %')).toBeInTheDocument();
    expect(screen.getByText('0.00%')).toBeInTheDocument();
    expect(screen.getByText('2.49%')).toBeInTheDocument();
  });

  it('renders Product & Support CSAT disclaimer and Data Quality gate/issues', async () => {
    const user = userEvent.setup();
    renderAt('/operations');
    await waitFor(() => {
      expect(screen.getByText('35.86 hrs')).toBeInTheDocument();
    });
    expect(screen.getByText('3.98')).toBeInTheDocument();

    // Navigate via sidebar to Data Quality
    await user.click(screen.getByRole('link', { name: /Data Quality/i }));
    await waitFor(() => {
      expect(screen.getByText('DQ-003')).toBeInTheDocument();
    });
    expect(screen.getAllByText(/REJECT_SUPERVISED_CLASSIFIER/i).length).toBeGreaterThanOrEqual(1);

    // Collapse sidebar toggle works
    await user.click(screen.getByRole('button', { name: /Collapse sidebar/i }));
    expect(screen.getByRole('button', { name: /Expand sidebar/i })).toBeInTheDocument();
  });
});
