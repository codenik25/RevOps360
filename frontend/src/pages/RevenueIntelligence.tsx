import React, { useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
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
  useRevenueByPlan,
  useRevenueByRegion,
  useRevenueGrowth,
  useRevenueMovements,
  useRevenueMrr,
} from '../hooks/useRevOpsQueries';
import { formatCurrency, formatPercent } from '../utils/formatters';

export const RevenueIntelligence: React.FC = () => {
  const { startDate, endDate, setStartDate, setEndDate, resetDates } = useGlobalDates();
  const [plan, setPlan] = useState('');
  const [region, setRegion] = useState('');
  const [channel, setChannel] = useState('');

  const mrrQuery = useRevenueMrr({
    start_date: startDate,
    end_date: endDate,
    plan: plan || undefined,
    region: region || undefined,
    channel: channel || undefined,
    page_size: 200,
  });
  const growthQuery = useRevenueGrowth({ start_date: startDate, end_date: endDate, page_size: 200 });
  const planQuery = useRevenueByPlan({
    start_date: startDate,
    end_date: endDate,
    plan: plan || undefined,
    page_size: 200,
  });
  const regionQuery = useRevenueByRegion({
    start_date: startDate,
    end_date: endDate,
    region: region || undefined,
    page_size: 200,
  });
  const moveQuery = useRevenueMovements({
    start_date: startDate,
    end_date: endDate,
    region: region || undefined,
    channel: channel || undefined,
    page_size: 200,
  });

  const error =
    mrrQuery.error || growthQuery.error || planQuery.error || regionQuery.error || moveQuery.error;
  const isLoading = mrrQuery.isLoading || growthQuery.isLoading || moveQuery.isLoading;

  const mrrItems = useMemo(() => mrrQuery.data?.items ?? [], [mrrQuery.data]);
  const moveItems = useMemo(() => moveQuery.data?.items ?? [], [moveQuery.data]);
  const growthItems = useMemo(() => growthQuery.data?.items ?? [], [growthQuery.data]);
  const latestMove = moveItems[moveItems.length - 1];
  const latestGrowth = growthItems[growthItems.length - 1];
  const latestYm = latestMove?.year_month ?? mrrItems[mrrItems.length - 1]?.year_month;

  const planBars = useMemo(() => {
    const items = planQuery.data?.items ?? [];
    const target = items[0]?.year_month ?? latestYm;
    return items.filter((i) => i.year_month === target).sort((a, b) => b.mrr_usd - a.mrr_usd);
  }, [planQuery.data, latestYm]);

  const regionBars = useMemo(() => {
    const items = regionQuery.data?.items ?? [];
    const target = items[0]?.year_month ?? latestYm;
    return items.filter((i) => i.year_month === target).sort((a, b) => b.mrr_usd - a.mrr_usd);
  }, [regionQuery.data, latestYm]);

  const totalMoves = useMemo(() => {
    return moveItems.reduce(
      (acc, r) => ({
        newMrr: acc.newMrr + r.new_mrr_usd,
        expansionMrr: acc.expansionMrr + r.expansion_mrr_usd,
        contractionMrr: acc.contractionMrr + r.contraction_mrr_usd,
        churnedMrr: acc.churnedMrr + r.account_churned_mrr_usd,
        netNewMrr: acc.netNewMrr + r.net_new_mrr_usd,
      }),
      { newMrr: 0, expansionMrr: 0, contractionMrr: 0, churnedMrr: 0, netNewMrr: 0 }
    );
  }, [moveItems]);

  return (
    <div className="space-y-5">
      <FilterBar
        startDate={startDate}
        endDate={endDate}
        onStartDateChange={setStartDate}
        onEndDateChange={setEndDate}
        selects={[
          {
            id: 'rev-plan-filter',
            label: 'Plan Tier',
            value: plan,
            onChange: setPlan,
            options: [
              { label: 'All Plans', value: '' },
              { label: 'Enterprise', value: 'Enterprise' },
              { label: 'Pro', value: 'Pro' },
              { label: 'Basic', value: 'Basic' },
            ],
          },
          {
            id: 'rev-region-filter',
            label: 'Region',
            value: region,
            onChange: setRegion,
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
            id: 'rev-channel-filter',
            label: 'Channel',
            value: channel,
            onChange: setChannel,
            options: [
              { label: 'All Channels', value: '' },
              { label: 'Organic', value: 'organic' },
              { label: 'Ads', value: 'ads' },
              { label: 'Event', value: 'event' },
              { label: 'Partner', value: 'partner' },
              { label: 'Other', value: 'other' },
            ],
          },
        ]}
        onReset={() => {
          resetDates();
          setPlan('');
          setRegion('');
          setChannel('');
        }}
      />

      <SyntheticNoticeBanner text="Recurring MRR/ARR only (excludes trials and pending Invoice Cash Revenue SRC-006)." />

      {error ? (
        <ErrorBanner
          error={error}
          onRetry={() => {
            mrrQuery.refetch();
            growthQuery.refetch();
            planQuery.refetch();
            regionQuery.refetch();
            moveQuery.refetch();
          }}
        />
      ) : isLoading ? (
        <LoadingSkeleton cards={6} rows={4} />
      ) : mrrItems.length === 0 ? (
        <EmptyState message="No recurring revenue records match the selected filters." />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <KpiCard
              title="New MRR (Period)"
              value={formatCurrency(totalMoves.newMrr, true)}
              subtitle={`Latest: ${formatCurrency(latestMove?.new_mrr_usd, true)}`}
              accent="cyan"
            />
            <KpiCard
              title="Expansion MRR"
              value={formatCurrency(totalMoves.expansionMrr, true)}
              subtitle={`Latest: ${formatCurrency(latestMove?.expansion_mrr_usd, true)}`}
              accent="blue"
            />
            <KpiCard
              title="Contraction MRR"
              value={formatCurrency(totalMoves.contractionMrr, true)}
              subtitle={`Latest: ${formatCurrency(latestMove?.contraction_mrr_usd, true)}`}
              accent="amber"
            />
            <KpiCard
              title="Churned MRR"
              value={formatCurrency(totalMoves.churnedMrr, true)}
              subtitle="Account-level 0-sub churn"
              accent="rose"
            />
            <KpiCard
              title="Net New MRR"
              value={formatCurrency(totalMoves.netNewMrr, true)}
              subtitle="New + Exp + React - Contr - Churn"
              accent="emerald"
            />
            <KpiCard
              title="Revenue Growth"
              value={formatPercent(latestGrowth?.mom_mrr_growth_pct)}
              subtitle={`3M Avg: ${formatPercent(latestGrowth?.rolling_3m_avg_growth_pct)}`}
              accent="violet"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <ChartCard
              title="Filtered MRR Trend"
              subtitle={`Server-filtered paid MRR (${mrrItems.length} months)`}
            >
              <AreaChart data={mrrItems}>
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
                  fillOpacity={0.2}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ChartCard>

            <ChartCard
              title="Monthly Revenue Movements"
              subtitle="Account-level waterfall decomposition (region & channel filterable)"
            >
              <BarChart data={moveItems}>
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
                <Bar dataKey="new_mrr_usd" name="New MRR" fill="#38bdf8" isAnimationActive={false} />
                <Bar dataKey="expansion_mrr_usd" name="Expansion MRR" fill="#60a5fa" isAnimationActive={false} />
                <Bar dataKey="contraction_mrr_usd" name="Contraction MRR" fill="#f59e0b" isAnimationActive={false} />
                <Bar dataKey="account_churned_mrr_usd" name="Churned MRR" fill="#f43f5e" isAnimationActive={false} />
              </BarChart>
            </ChartCard>

            <ChartCard
              title={`Plan Distribution (${planBars[0]?.year_month ?? ''})`}
              subtitle="Plan tier & billing frequency MRR"
            >
              <BarChart
                data={planBars.map((p) => ({
                  ...p,
                  plan_label: `${p.plan_tier} (${p.billing_frequency})`,
                }))}
                layout="vertical"
              >
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  stroke="#94a3b8"
                  fontSize={11}
                  tickFormatter={(v) => formatCurrency(Number(v), true)}
                />
                <YAxis type="category" dataKey="plan_label" stroke="#94a3b8" fontSize={11} width={135} />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE}
                  formatter={(v: number) => [formatCurrency(v), 'MRR']}
                />
                <Bar dataKey="mrr_usd" fill="#818cf8" radius={[0, 4, 4, 0]} isAnimationActive={false} />
              </BarChart>
            </ChartCard>

            <ChartCard
              title="Monthly Growth Comparison"
              subtitle="MoM MRR Growth % vs. 3-Month Rolling Average Growth %"
            >
              <ComposedChart data={growthItems}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis
                  yAxisId="left"
                  stroke="#94a3b8"
                  fontSize={11}
                  tickFormatter={(v) => formatCurrency(Number(v), true)}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  stroke="#a78bfa"
                  fontSize={11}
                  tickFormatter={(v) => `${v}%`}
                />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar
                  yAxisId="left"
                  dataKey="net_new_mrr_usd"
                  name="Net New MRR ($)"
                  fill="#1e3a5f"
                  isAnimationActive={false}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="mom_mrr_growth_pct"
                  name="MoM Growth %"
                  stroke="#38bdf8"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="rolling_3m_avg_growth_pct"
                  name="3M Rolling Avg %"
                  stroke="#a78bfa"
                  strokeDasharray="4 2"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </ComposedChart>
            </ChartCard>
          </div>

          <ChartCard
            title={`Regional Revenue (${regionBars[0]?.year_month ?? ''})`}
            subtitle="Country MRR & ARPC breakdown"
            height={240}
          >
            <BarChart data={regionBars}>
              <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
              <XAxis dataKey="country" stroke="#94a3b8" fontSize={11} />
              <YAxis
                stroke="#94a3b8"
                fontSize={11}
                tickFormatter={(v) => formatCurrency(Number(v), true)}
              />
              <Tooltip
                contentStyle={CHART_TOOLTIP_STYLE}
                formatter={(v: number, name: string) => [formatCurrency(v), name]}
              />
              <Bar dataKey="mrr_usd" name="Country MRR" fill="#38bdf8" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ChartCard>
        </>
      )}
    </div>
  );
};
