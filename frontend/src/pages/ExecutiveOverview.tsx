import React from 'react';
import {
  Area,
  AreaChart,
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
import { DollarSign, Percent, TrendingUp, Users } from 'lucide-react';
import { useGlobalDates } from '../hooks/useGlobalDates';
import { KpiCard } from '../components/cards/KpiCard';
import { ChartCard } from '../components/charts/ChartCard';
import { CHART_TOOLTIP_STYLE } from '../components/charts/chartTheme';
import {
  EmptyState,
  ErrorBanner,
  LoadingSkeleton,
  SyntheticNoticeBanner,
} from '../components/feedback/StatePanels';
import { FilterBar } from '../components/filters/FilterBar';
import {
  useExecutiveOverview,
  useExecutiveTrends,
  useRevenueByPlan,
  useRevenueByRegion,
} from '../hooks/useRevOpsQueries';
import { formatCurrency, formatNumber, formatPercent } from '../utils/formatters';

export const ExecutiveOverview: React.FC = () => {
  const { startDate, endDate, setStartDate, setEndDate, resetDates } = useGlobalDates();
  const dateFilter = { start_date: startDate, end_date: endDate };

  const overviewQuery = useExecutiveOverview(dateFilter);
  const trendsQuery = useExecutiveTrends(dateFilter);
  const planQuery = useRevenueByPlan({ ...dateFilter, page_size: 200 });
  const regionQuery = useRevenueByRegion({ ...dateFilter, page_size: 200 });

  const isLoading =
    overviewQuery.isLoading ||
    trendsQuery.isLoading ||
    planQuery.isLoading ||
    regionQuery.isLoading;
  const error = overviewQuery.error || trendsQuery.error || planQuery.error || regionQuery.error;

  const snap = overviewQuery.data?.snapshot_kpis;
  const trendItems = trendsQuery.data?.items ?? [];

  // Aggregate latest snapshot month within active date window for Plan & Region charts
  const latestMonth = snap?.year_month;
  const planLatest = React.useMemo(() => {
    const items = planQuery.data?.items ?? [];
    const targetMonth = latestMonth || items[0]?.year_month;
    const grouped: Record<string, { plan_tier: string; mrr_usd: number }> = {};
    for (const row of items) {
      if (row.year_month !== targetMonth) continue;
      if (!grouped[row.plan_tier]) {
        grouped[row.plan_tier] = { plan_tier: row.plan_tier, mrr_usd: 0 };
      }
      grouped[row.plan_tier].mrr_usd += row.mrr_usd;
    }
    return Object.values(grouped).sort((a, b) => b.mrr_usd - a.mrr_usd);
  }, [planQuery.data, latestMonth]);

  const regionLatest = React.useMemo(() => {
    const items = regionQuery.data?.items ?? [];
    const targetMonth = latestMonth || items[0]?.year_month;
    return items
      .filter((r) => r.year_month === targetMonth)
      .sort((a, b) => b.mrr_usd - a.mrr_usd);
  }, [regionQuery.data, latestMonth]);

  return (
    <div className="space-y-5">
      <FilterBar
        startDate={startDate}
        endDate={endDate}
        onStartDateChange={setStartDate}
        onEndDateChange={setEndDate}
        onReset={resetDates}
      />

      {overviewQuery.data ? <SyntheticNoticeBanner text={overviewQuery.data.disclaimer} /> : null}

      {error ? (
        <ErrorBanner
          error={error}
          onRetry={() => {
            overviewQuery.refetch();
            trendsQuery.refetch();
            planQuery.refetch();
            regionQuery.refetch();
          }}
        />
      ) : isLoading ? (
        <LoadingSkeleton cards={6} rows={4} />
      ) : !snap ? (
        <EmptyState message="No executive KPI snapshots match the selected date range." />
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <KpiCard
              title="MRR"
              value={formatCurrency(snap.mrr_usd, true)}
              subtitle={`${formatCurrency(snap.mrr_usd)} · As of ${snap.year_month}`}
              accent="cyan"
              icon={<DollarSign className="h-4 w-4" />}
            />
            <KpiCard
              title="ARR"
              value={formatCurrency(snap.arr_usd, true)}
              subtitle="Normalized MRR × 12"
              accent="blue"
              icon={<DollarSign className="h-4 w-4" />}
            />
            <KpiCard
              title="MoM Growth"
              value={formatPercent(snap.mom_mrr_growth_pct)}
              subtitle={`Net New ${formatCurrency(snap.net_new_mrr_usd, true)}`}
              accent="violet"
              icon={<TrendingUp className="h-4 w-4" />}
            />
            <KpiCard
              title="Active Paying"
              value={formatNumber(snap.active_paying_accounts)}
              subtitle={`${formatNumber(snap.active_paid_subscriptions)} paid subs`}
              accent="emerald"
              icon={<Users className="h-4 w-4" />}
            />
            <KpiCard
              title="NRR"
              value={formatPercent(snap.nrr_pct)}
              subtitle="Opening cohort net dollar retention"
              accent="cyan"
              icon={<Percent className="h-4 w-4" />}
            />
            <KpiCard
              title="GRR"
              value={formatPercent(snap.grr_pct)}
              subtitle="Opening cohort gross retention (≤100%)"
              accent="blue"
              icon={<Percent className="h-4 w-4" />}
            />
          </div>

          {/* Primary Charts */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <ChartCard
              title="Monthly Recurring Revenue (MRR) Trend"
              subtitle="Excludes trial subscriptions (is_trial = FALSE)"
            >
              <AreaChart data={trendItems}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis
                  stroke="#94a3b8"
                  fontSize={11}
                  tickFormatter={(v) => formatCurrency(Number(v), true)}
                />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE}
                  formatter={(v: number) => [formatCurrency(v), 'MRR']}
                />
                <Area
                  type="monotone"
                  dataKey="mrr_usd"
                  stroke="#38bdf8"
                  fill="#38bdf8"
                  fillOpacity={0.18}
                  strokeWidth={2}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ChartCard>

            <ChartCard
              title="Annual Recurring Revenue (ARR) Trend"
              subtitle="Point-in-time annualized run-rate (MRR × 12)"
            >
              <LineChart data={trendItems}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis
                  stroke="#94a3b8"
                  fontSize={11}
                  tickFormatter={(v) => formatCurrency(Number(v), true)}
                />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE}
                  formatter={(v: number) => [formatCurrency(v), 'ARR']}
                />
                <Line
                  type="monotone"
                  dataKey="arr_usd"
                  stroke="#818cf8"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ChartCard>

            <ChartCard
              title="Monthly Revenue Movements (Waterfall Components)"
              subtitle="New, Expansion, Contraction & Account Churned MRR"
            >
              <BarChart data={trendItems}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis
                  stroke="#94a3b8"
                  fontSize={11}
                  tickFormatter={(v) => formatCurrency(Number(v), true)}
                />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE}
                  formatter={(v: number, name: string) => [formatCurrency(v), name]}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="new_mrr_usd" name="New MRR" fill="#38bdf8" stackId="pos" isAnimationActive={false} />
                <Bar dataKey="expansion_mrr_usd" name="Expansion MRR" fill="#60a5fa" stackId="pos" isAnimationActive={false} />
                <Bar dataKey="contraction_mrr_usd" name="Contraction MRR" fill="#f59e0b" isAnimationActive={false} />
                <Bar dataKey="account_churned_mrr_usd" name="Churned MRR" fill="#f43f5e" isAnimationActive={false} />
              </BarChart>
            </ChartCard>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <ChartCard
                title={`Revenue by Plan (${latestMonth ?? ''})`}
                subtitle="Paid tiers only"
                height={280}
              >
                <BarChart data={planLatest} layout="vertical">
                  <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                  <XAxis
                    type="number"
                    stroke="#94a3b8"
                    fontSize={11}
                    tickFormatter={(v) => formatCurrency(Number(v), true)}
                  />
                  <YAxis type="category" dataKey="plan_tier" stroke="#94a3b8" fontSize={11} width={75} />
                  <Tooltip
                    contentStyle={CHART_TOOLTIP_STYLE}
                    formatter={(v: number) => [formatCurrency(v), 'MRR']}
                  />
                  <Bar dataKey="mrr_usd" radius={[0, 4, 4, 0]} isAnimationActive={false}>
                    {planLatest.map((entry, idx) => (
                      <Cell
                        key={entry.plan_tier}
                        fill={['#38bdf8', '#60a5fa', '#a78bfa'][idx % 3]}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ChartCard>

              <ChartCard
                title={`Revenue by Region (${latestMonth ?? ''})`}
                subtitle="Country MRR breakdown"
                height={280}
              >
                <BarChart data={regionLatest} layout="vertical">
                  <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                  <XAxis
                    type="number"
                    stroke="#94a3b8"
                    fontSize={11}
                    tickFormatter={(v) => formatCurrency(Number(v), true)}
                  />
                  <YAxis type="category" dataKey="country" stroke="#94a3b8" fontSize={11} width={40} />
                  <Tooltip
                    contentStyle={CHART_TOOLTIP_STYLE}
                    formatter={(v: number) => [formatCurrency(v), 'MRR']}
                  />
                  <Bar dataKey="mrr_usd" fill="#60a5fa" radius={[0, 4, 4, 0]} isAnimationActive={false} />
                </BarChart>
              </ChartCard>
            </div>
          </div>

          {/* Dynamic API-Driven Executive Insights */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4 lg:col-span-2">
              <h3 className="text-sm font-semibold text-slate-100">
                API-Derived Executive Summary ({snap.year_month})
              </h3>
              <ul className="mt-2.5 space-y-1.5 text-xs text-slate-300">
                <li>
                  • Snapshot MRR stands at{' '}
                  <strong className="text-cyan-300">{formatCurrency(snap.mrr_usd)}</strong> (ARR{' '}
                  <strong className="text-slate-100">{formatCurrency(snap.arr_usd)}</strong>) across{' '}
                  <strong>{formatNumber(snap.active_paying_accounts)}</strong> active paying accounts
                  and <strong>{formatNumber(snap.active_paid_subscriptions)}</strong> active paid
                  subscriptions (ARPC {formatCurrency(snap.arpc_usd)}).
                </li>
                <li>
                  • Opening cohort NRR is{' '}
                  <strong className="text-cyan-300">{formatPercent(snap.nrr_pct)}</strong> while GRR is{' '}
                  <strong className="text-blue-300">{formatPercent(snap.grr_pct)}</strong>, with{' '}
                  <strong>{formatPercent(snap.customer_churn_rate_pct)}</strong> account logo churn vs.{' '}
                  <strong>{formatPercent(snap.subscription_churn_rate_pct)}</strong> subscription churn.
                </li>
                <li>
                  • Selected-window cumulative Expansion MRR totaled{' '}
                  <strong>
                    {formatCurrency(overviewQuery.data?.period_totals?.total_expansion_mrr_usd)}
                  </strong>{' '}
                  versus{' '}
                  <strong>
                    {formatCurrency(overviewQuery.data?.period_totals?.total_new_mrr_usd)}
                  </strong>{' '}
                  in New MRR (note: concurrent synthetic subscriptions drive account expansion).
                </li>
              </ul>
            </div>

            <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4">
              <h3 className="text-sm font-semibold text-slate-100">
                Unavailable / Pending KPIs
              </h3>
              <ul className="mt-2 space-y-1.5 text-xs text-amber-300/90">
                {(overviewQuery.data?.pending_kpis ?? []).map((item) => (
                  <li key={item}>• {item}</li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
