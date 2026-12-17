import React, { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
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
  EmptyState,
  ErrorBanner,
  LoadingSkeleton,
  SyntheticNoticeBanner,
} from '../components/feedback/StatePanels';
import { FilterBar } from '../components/filters/FilterBar';
import { useFeatureUsage, useSupportMetrics } from '../hooks/useRevOpsQueries';
import { formatDecimal, formatNumber, formatPercent } from '../utils/formatters';

export const ProductSupport: React.FC = () => {
  const { startDate, endDate, setStartDate, setEndDate, resetDates } = useGlobalDates();
  const [priority, setPriority] = useState('');
  const [betaFilter, setBetaFilter] = useState('');

  const supportQuery = useSupportMetrics({
    start_date: startDate,
    end_date: endDate,
    priority: priority || undefined,
    page_size: 200,
  });
  const usageQuery = useFeatureUsage({
    is_beta: betaFilter === '' ? undefined : betaFilter === 'true',
    page_size: 100,
  });

  const error = supportQuery.error || usageQuery.error;
  const isLoading = supportQuery.isLoading || usageQuery.isLoading;

  const supportItems = useMemo(() => supportQuery.data?.items ?? [], [supportQuery.data]);
  const usageItems = useMemo(() => usageQuery.data?.items ?? [], [usageQuery.data]);

  const totals = useMemo(() => {
    const totalTickets = supportItems.reduce((s, r) => s + r.total_tickets, 0);
    const totalRated = supportItems.reduce((s, r) => s + r.csat_rated_tickets, 0);
    const weightedRes = supportItems.reduce(
      (s, r) => s + (r.avg_resolution_hours ?? 0) * r.total_tickets,
      0
    );
    const weightedCsat = supportItems.reduce(
      (s, r) => s + (r.avg_satisfaction_score ?? 0) * r.csat_rated_tickets,
      0
    );
    const totalUsageVol = usageItems.reduce((s, r) => s + r.total_usage_count, 0);
    const totalUsageInWin = usageItems.reduce((s, r) => s + r.in_window_events, 0);
    const totalUsageOutWin = usageItems.reduce((s, r) => s + r.out_of_window_events, 0);

    return {
      totalTickets,
      totalRated,
      csatCoverage: totalTickets > 0 ? (totalRated / totalTickets) * 100 : null,
      avgResolution: totalTickets > 0 ? weightedRes / totalTickets : null,
      avgCsat: totalRated > 0 ? weightedCsat / totalRated : null,
      totalUsageVol,
      totalUsageInWin,
      totalUsageOutWin,
    };
  }, [supportItems, usageItems]);

  const monthlySupport = useMemo(() => {
    const map: Record<
      string,
      { year_month: string; tickets: number; rated: number; resSum: number; csatSum: number }
    > = {};
    for (const r of supportItems) {
      if (!map[r.year_month]) {
        map[r.year_month] = { year_month: r.year_month, tickets: 0, rated: 0, resSum: 0, csatSum: 0 };
      }
      map[r.year_month].tickets += r.total_tickets;
      map[r.year_month].rated += r.csat_rated_tickets;
      map[r.year_month].resSum += (r.avg_resolution_hours ?? 0) * r.total_tickets;
      map[r.year_month].csatSum += (r.avg_satisfaction_score ?? 0) * r.csat_rated_tickets;
    }
    return Object.values(map)
      .sort((a, b) => a.year_month.localeCompare(b.year_month))
      .map((m) => ({
        year_month: m.year_month,
        tickets: m.tickets,
        avg_resolution_hours: m.tickets > 0 ? Number((m.resSum / m.tickets).toFixed(2)) : null,
        avg_csat: m.rated > 0 ? Number((m.csatSum / m.rated).toFixed(2)) : null,
      }));
  }, [supportItems]);

  const topFeatures = useMemo(() => usageItems.slice(0, 12), [usageItems]);

  return (
    <div className="space-y-5">
      <FilterBar
        startDate={startDate}
        endDate={endDate}
        onStartDateChange={setStartDate}
        onEndDateChange={setEndDate}
        selects={[
          {
            id: 'ops-priority-filter',
            label: 'Ticket Priority',
            value: priority,
            onChange: setPriority,
            options: [
              { label: 'All Priorities', value: '' },
              { label: 'Urgent', value: 'urgent' },
              { label: 'High', value: 'high' },
              { label: 'Medium', value: 'medium' },
              { label: 'Low', value: 'low' },
            ],
          },
          {
            id: 'ops-beta-filter',
            label: 'Feature Release',
            value: betaFilter,
            onChange: setBetaFilter,
            options: [
              { label: 'All Features', value: '' },
              { label: 'Beta Only', value: 'true' },
              { label: 'Standard Only', value: 'false' },
            ],
          },
        ]}
        onReset={() => {
          resetDates();
          setPriority('');
          setBetaFilter('');
        }}
      />

      <SyntheticNoticeBanner
        tone="warning"
        text="41.25% of support tickets (825/2,000) lack CSAT ratings (observed scores 3–5 only; NULLs preserved). 77.73% of telemetry events fall outside subscription dates (DQ-002)."
      />

      {error ? (
        <ErrorBanner
          error={error}
          onRetry={() => {
            supportQuery.refetch();
            usageQuery.refetch();
          }}
        />
      ) : isLoading ? (
        <LoadingSkeleton cards={5} rows={2} />
      ) : supportItems.length === 0 && usageItems.length === 0 ? (
        <EmptyState message="No support or feature usage data matches the selected filters." />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <KpiCard
              title="Feature Usage Volume"
              value={formatNumber(totals.totalUsageVol)}
              subtitle={`${formatNumber(totals.totalUsageInWin)} in-window / ${formatNumber(totals.totalUsageOutWin)} out-window`}
              accent="cyan"
            />
            <KpiCard
              title="Features Tracked"
              value={formatNumber(usageItems.length)}
              subtitle="Across active/beta telemetry"
              accent="blue"
            />
            <KpiCard
              title="Support Ticket Volume"
              value={formatNumber(totals.totalTickets)}
              subtitle={
                priority
                  ? 'Priority-filtered (1,077 total tickets precede signup)'
                  : '1,077 tickets precede account signup_date'
              }
              accent="violet"
            />
            <KpiCard
              title="Avg Resolution Time"
              value={`${formatDecimal(totals.avgResolution)} hrs`}
              subtitle="Weighted mean across tickets"
              accent="amber"
            />
            <KpiCard
              title="Avg Satisfaction Score"
              value={formatDecimal(totals.avgCsat)}
              subtitle={`Rated coverage: ${formatPercent(totals.csatCoverage)} (3–5 scale)`}
              accent="emerald"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <ChartCard
              title="Top 12 Features by Usage Volume"
              subtitle="In-window vs. out-of-window telemetry events (DQ-002 preserved)"
            >
              <BarChart data={topFeatures} layout="vertical">
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis
                  type="category"
                  dataKey="feature_name"
                  stroke="#94a3b8"
                  fontSize={11}
                  width={105}
                  interval={0}
                />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="in_window_events" name="In-Window Events" stackId="a" fill="#38bdf8" isAnimationActive={false} />
                <Bar dataKey="out_of_window_events" name="Out-of-Window Events" stackId="a" fill="#64748b" isAnimationActive={false} />
              </BarChart>
            </ChartCard>

            <ChartCard
              title="Monthly Support Volume & Resolution Hours"
              subtitle="Ticket load vs. average resolution duration"
            >
              <LineChart data={monthlySupport}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis yAxisId="left" stroke="#94a3b8" fontSize={11} />
                <YAxis yAxisId="right" orientation="right" stroke="#a78bfa" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey="tickets"
                  name="Support Tickets"
                  stroke="#38bdf8"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="avg_resolution_hours"
                  name="Avg Resolution (hrs)"
                  stroke="#a78bfa"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ChartCard>
          </div>

          <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4 text-xs text-slate-300">
            <h3 className="text-sm font-semibold text-slate-100">
              Satisfaction Score (CSAT) & Telemetry Measurement Notes
            </h3>
            <p className="mt-1.5">
              Missing satisfaction scores (<strong className="text-amber-300">41.25%</strong> of
              tickets) are preserved as SQL <code>NULL</code> and excluded from averages rather than
              imputed as zero. Observed CSAT ratings only contain values 3, 4, and 5, creating
              upward bias relative to standard 1–5 surveys.
            </p>
          </div>
        </>
      )}
    </div>
  );
};
