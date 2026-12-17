import React, { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useGlobalDates } from '../hooks/useGlobalDates';
import { KpiCard } from '../components/cards/KpiCard';
import { ChartCard } from '../components/charts/ChartCard';
import { CHART_TOOLTIP_STYLE } from '../components/charts/chartTheme';
import {
  ErrorBanner,
  LoadingSkeleton,
  SyntheticNoticeBanner,
} from '../components/feedback/StatePanels';
import { FilterBar } from '../components/filters/FilterBar';
import { DataTable, type ColumnDef } from '../components/tables/DataTable';
import {
  useAllCustomerHealth,
  useCustomerAcquisition,
  useCustomerHealth,
  useCustomerSegments,
  useCustomerSummary,
} from '../hooks/useRevOpsQueries';
import type { CustomerHealthItem } from '../types/api';
import {
  formatCurrency,
  formatCurrencyExact,
  formatDecimal,
  formatNumber,
  formatPercent,
} from '../utils/formatters';

export const CustomerIntelligence: React.FC = () => {
  const { startDate, endDate, setStartDate, setEndDate, resetDates } = useGlobalDates();
  const [region, setRegion] = useState('');
  const [channel, setChannel] = useState('');
  const [riskTier, setRiskTier] = useState('');
  const [page, setPage] = useState(1);

  const summaryQuery = useCustomerSummary({
    region: region || undefined,
    channel: channel || undefined,
  });
  const acqQuery = useCustomerAcquisition({
    start_date: startDate,
    end_date: endDate,
    channel: channel || undefined,
    page_size: 200,
  });
  const segQuery = useCustomerSegments({
    region: region || undefined,
    channel: channel || undefined,
    page_size: 200,
  });
  const healthQuery = useCustomerHealth({
    region: region || undefined,
    channel: channel || undefined,
    risk_tier: riskTier || undefined,
    page,
    page_size: 15,
  });
  // Fetch all pages of account risk tiers so distribution reflects full population (e.g. 500 accounts)
  const healthAllQuery = useAllCustomerHealth({
    region: region || undefined,
    channel: channel || undefined,
  });

  const error = summaryQuery.error || acqQuery.error || segQuery.error || healthQuery.error;
  const isLoading = summaryQuery.isLoading || healthQuery.isLoading;

  const acqMonthly = useMemo(() => {
    const map: Record<string, { year_month: string; total_signups: number; new_paying_accounts: number }> = {};
    for (const r of acqQuery.data?.items ?? []) {
      if (!map[r.year_month]) {
        map[r.year_month] = { year_month: r.year_month, total_signups: 0, new_paying_accounts: 0 };
      }
      map[r.year_month].total_signups += r.total_signups;
      map[r.year_month].new_paying_accounts += r.new_paying_accounts;
    }
    return Object.values(map).sort((a, b) => a.year_month.localeCompare(b.year_month));
  }, [acqQuery.data]);

  const industrySegs = useMemo(() => {
    const map: Record<string, { industry: string; mrr: number; accounts: number }> = {};
    for (const s of segQuery.data?.items ?? []) {
      if (!map[s.industry]) {
        map[s.industry] = { industry: s.industry, mrr: 0, accounts: 0 };
      }
      map[s.industry].mrr += s.total_current_mrr_usd;
      map[s.industry].accounts += s.active_paying_accounts;
    }
    return Object.values(map).sort((a, b) => b.mrr - a.mrr);
  }, [segQuery.data]);

  const riskDist = useMemo(() => {
    const counts: Record<string, number> = { High: 0, Medium: 0, Low: 0 };
    for (const r of healthAllQuery.data ?? []) {
      if (r.risk_tier && counts[r.risk_tier] !== undefined) {
        counts[r.risk_tier] += 1;
      }
    }
    return [
      { tier: 'High', count: counts.High, color: '#f43f5e' },
      { tier: 'Medium', count: counts.Medium, color: '#f59e0b' },
      { tier: 'Low', count: counts.Low, color: '#10b981' },
    ];
  }, [healthAllQuery.data]);
  const riskDistTotal = (healthAllQuery.data ?? []).length;

  const overallClv = summaryQuery.data?.clv_segments.find((c) => c.segment_type === 'Overall');

  const columns: ColumnDef<CustomerHealthItem>[] = [
    {
      key: 'account_id',
      header: 'Account',
      sortValue: (r) => r.account_id,
      render: (r) => (
        <div>
          <div className="font-mono text-xs font-semibold text-cyan-300">{r.account_id}</div>
          <div className="text-[11px] text-slate-400">{r.industry}</div>
        </div>
      ),
    },
    {
      key: 'country',
      header: 'Region',
      sortValue: (r) => r.country,
      render: (r) => r.country,
    },
    {
      key: 'channel_code',
      header: 'Channel',
      sortValue: (r) => r.channel_code,
      render: (r) => <span className="capitalize">{r.channel_code}</span>,
    },
    {
      key: 'current_mrr_usd',
      header: 'MRR Exposure',
      align: 'right',
      sortValue: (r) => r.current_mrr_usd,
      render: (r) => formatCurrencyExact(r.current_mrr_usd),
    },
    {
      key: 'heuristic_risk_score',
      header: 'Heuristic Risk Index',
      align: 'right',
      sortValue: (r) => r.heuristic_risk_score,
      render: (r) => {
        const badgeColor =
          r.risk_tier === 'High'
            ? 'bg-rose-950/60 text-rose-300 border-rose-500/40'
            : r.risk_tier === 'Medium'
              ? 'bg-amber-950/60 text-amber-300 border-amber-500/40'
              : 'bg-emerald-950/60 text-emerald-300 border-emerald-500/40';
        return (
          <div className="inline-flex items-center gap-2">
            <span className="tabular-nums">{formatDecimal(r.heuristic_risk_score, 1)}</span>
            <span className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${badgeColor}`}>
              {r.risk_tier ?? '—'}
            </span>
          </div>
        );
      },
    },
    {
      key: 'status',
      header: 'Subs / Churn Flags',
      render: (r) => (
        <div className="text-[11px] text-slate-300">
          {r.current_active_paid_subs} active / {r.lifetime_churned_paid_subs} sub-churn
          {r.dq_churn_indicator_conflict_flag ? (
            <span className="ml-1.5 rounded bg-amber-950/60 px-1 py-0.5 text-[10px] text-amber-300">
              DQ-003
            </span>
          ) : null}
        </div>
      ),
    },
  ];

  const sum = summaryQuery.data;

  return (
    <div className="space-y-5">
      <FilterBar
        startDate={startDate}
        endDate={endDate}
        onStartDateChange={setStartDate}
        onEndDateChange={setEndDate}
        selects={[
          {
            id: 'cust-region-filter',
            label: 'Region',
            value: region,
            onChange: (v) => {
              setRegion(v);
              setPage(1);
            },
            options: [
              { label: 'All Regions', value: '' },
              { label: 'US', value: 'US' },
              { label: 'UK', value: 'UK' },
              { label: 'IN', value: 'IN' },
              { label: 'AU', value: 'AU' },
              { label: 'DE', value: 'DE' },
              { label: 'CA', value: 'CA' },
              { label: 'FR', value: 'FR' },
            ],
          },
          {
            id: 'cust-channel-filter',
            label: 'Channel',
            value: channel,
            onChange: (v) => {
              setChannel(v);
              setPage(1);
            },
            options: [
              { label: 'All Channels', value: '' },
              { label: 'Organic', value: 'organic' },
              { label: 'Ads', value: 'ads' },
              { label: 'Event', value: 'event' },
              { label: 'Partner', value: 'partner' },
              { label: 'Other', value: 'other' },
            ],
          },
          {
            id: 'cust-risk-filter',
            label: 'Heuristic Risk Tier',
            value: riskTier,
            onChange: (v) => {
              setRiskTier(v);
              setPage(1);
            },
            options: [
              { label: 'All Tiers', value: '' },
              { label: 'High (≥42)', value: 'High' },
              { label: 'Medium (30–41.9)', value: 'Medium' },
              { label: 'Low (<30)', value: 'Low' },
            ],
          },
        ]}
        onReset={() => {
          resetDates();
          setRegion('');
          setChannel('');
          setRiskTier('');
          setPage(1);
        }}
      />

      {sum ? <SyntheticNoticeBanner text={sum.clv_disclaimer} tone="warning" /> : null}

      {error ? (
        <ErrorBanner
          error={error}
          onRetry={() => {
            summaryQuery.refetch();
            acqQuery.refetch();
            segQuery.refetch();
            healthQuery.refetch();
            healthAllQuery.refetch();
          }}
        />
      ) : isLoading || !sum ? (
        <LoadingSkeleton cards={4} rows={2} />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard
              title="Active Paying Customers"
              value={formatNumber(sum.active_paying_accounts)}
              subtitle={`${formatNumber(sum.total_accounts)} total accounts in filter`}
              accent="cyan"
            />
            <KpiCard
              title="Median Account MRR"
              value={formatCurrency(sum.median_mrr_per_account_usd)}
              subtitle={`Mean: ${formatCurrency(sum.mean_mrr_per_account_usd)}`}
              accent="blue"
            />
            <KpiCard
              title="Gross Revenue CLV (Logo)"
              value={formatCurrency(overallClv?.gross_revenue_clv_logo_usd, true)}
              subtitle="100% Gross Margin assumption (TBD)"
              badge="Not Profit CLV"
              accent="violet"
            />
            <KpiCard
              title="Sub-Churn Implied CLV"
              value={formatCurrency(overallClv?.sub_churn_implied_clv_usd, true)}
              subtitle={`Realized MRR/Acct: ${formatCurrency(overallClv?.avg_realized_cumulative_mrr_usd, true)}`}
              accent="emerald"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <ChartCard
              title="Customer Acquisition Trend"
              subtitle="Monthly account signups vs. new paying logo conversions"
            >
              <LineChart data={acqMonthly}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  type="monotone"
                  dataKey="total_signups"
                  name="Account Signups"
                  stroke="#38bdf8"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="new_paying_accounts"
                  name="New Paying Accounts"
                  stroke="#a78bfa"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ChartCard>

            <ChartCard
              title="Industry Segmentation (MRR)"
              subtitle="Current paid MRR by industry vertical"
            >
              <BarChart data={industrySegs} layout="vertical">
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  stroke="#94a3b8"
                  fontSize={11}
                  tickFormatter={(v) => formatCurrency(Number(v), true)}
                />
                <YAxis type="category" dataKey="industry" stroke="#94a3b8" fontSize={11} width={95} />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE}
                  formatter={(v: number) => [formatCurrency(v), 'MRR']}
                />
                <Bar dataKey="mrr" fill="#60a5fa" radius={[0, 4, 4, 0]} isAnimationActive={false} />
              </BarChart>
            </ChartCard>

            <ChartCard
              title="Heuristic Health Risk Distribution"
              subtitle={`N = ${formatNumber(riskDistTotal)} accounts · Uncalibrated 0–100 index (NOT churn probability)`}
            >
              <BarChart data={riskDist}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="tier" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Bar dataKey="count" name="Accounts" radius={[4, 4, 0, 0]} isAnimationActive={false}>
                  {riskDist.map((d) => (
                    <Cell key={d.tier} fill={d.color} />
                  ))}
                </Bar>
              </BarChart>
            </ChartCard>
          </div>

          {/* Gross Revenue CLV Breakdown Table */}
          <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4">
            <h3 className="text-sm font-semibold text-slate-100">
              Gross Revenue CLV by Segment (100% Gross Margin Assumption · TBD)
            </h3>
            <p className="mt-0.5 text-xs text-slate-400">
              Segments with 0.00% strict account logo churn display — rather than fabricated denominators.
            </p>
            <div className="mt-3 overflow-x-auto">
              <table className="min-w-full divide-y divide-[#1f2b42] text-xs">
                <thead className="text-left text-[11px] uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">Segment</th>
                    <th className="py-2 pr-4 text-right">Paying Accts</th>
                    <th className="py-2 pr-4 text-right">ARPC</th>
                    <th className="py-2 pr-4 text-right">Logo Churn %</th>
                    <th className="py-2 pr-4 text-right">Gross Rev CLV (Logo)</th>
                    <th className="py-2 pr-4 text-right">Sub-Churn Implied CLV</th>
                    <th className="py-2 text-right">Avg Realized MRR</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1f2b42]/60 text-slate-200">
                  {sum.clv_segments
                    .filter((c) => ['Overall', 'Primary Plan Tier', 'Channel'].includes(c.segment_type))
                    .map((c) => (
                      <tr key={`${c.segment_type}-${c.segment_value}`}>
                        <td className="py-2 pr-4">
                          <span className="text-slate-400">{c.segment_type}:</span>{' '}
                          <span className="font-medium text-slate-100">{c.segment_value}</span>
                        </td>
                        <td className="py-2 pr-4 text-right tabular-nums">
                          {formatNumber(c.latest_paying_accounts)}
                        </td>
                        <td className="py-2 pr-4 text-right tabular-nums">
                          {formatCurrency(c.latest_arpc_usd)}
                        </td>
                        <td className="py-2 pr-4 text-right tabular-nums">
                          {formatPercent(c.avg_monthly_logo_churn_pct, 4)}
                        </td>
                        <td className="py-2 pr-4 text-right tabular-nums">
                          {formatCurrency(c.gross_revenue_clv_logo_usd, true)}
                        </td>
                        <td className="py-2 pr-4 text-right tabular-nums">
                          {formatCurrency(c.sub_churn_implied_clv_usd, true)}
                        </td>
                        <td className="py-2 text-right tabular-nums">
                          {formatCurrency(c.avg_realized_cumulative_mrr_usd)}
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                Customer Health & Risk Triage Directory
              </h3>
              <span className="text-xs text-amber-300/90">
                Heuristic Index (0–100, is_calibrated_probability = false)
              </span>
            </div>
            <DataTable
              columns={columns}
              rows={healthQuery.data?.items ?? []}
              rowKey={(r) => r.account_id}
              pagination={healthQuery.data?.pagination}
              onPageChange={setPage}
            />
          </div>
        </>
      )}
    </div>
  );
};
