import React, { useMemo } from 'react';
import {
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
import {
  useRetentionChurn,
  useRetentionCohorts,
  useRetentionOverview,
} from '../hooks/useRevOpsQueries';
import { formatPercent } from '../utils/formatters';

const COHORT_OFFSETS = [0, 1, 3, 6, 9, 12];

export const RetentionAnalytics: React.FC = () => {
  const { startDate, endDate, setStartDate, setEndDate, resetDates } = useGlobalDates();
  const dateFilter = { start_date: startDate, end_date: endDate, page_size: 200 };

  const overviewQuery = useRetentionOverview(dateFilter);
  const churnQuery = useRetentionChurn(dateFilter);
  const cohortQuery = useRetentionCohorts({ start_date: startDate, end_date: endDate, page_size: 200 });

  const error = overviewQuery.error || churnQuery.error || cohortQuery.error;
  const isLoading = overviewQuery.isLoading || churnQuery.isLoading;

  const overviewItems = useMemo(() => overviewQuery.data?.items ?? [], [overviewQuery.data]);
  const churnItems = useMemo(() => churnQuery.data?.monthly_churn ?? [], [churnQuery.data]);
  const latestRet = overviewItems[overviewItems.length - 1];
  const latestChurn = churnItems[churnItems.length - 1];

  const combinedTrend = useMemo(() => {
    const churnMap = new Map(churnItems.map((c) => [c.year_month, c]));
    return overviewItems.map((o) => {
      const ch = churnMap.get(o.year_month);
      return {
        year_month: o.year_month,
        nrr_pct: o.nrr_pct,
        grr_pct: o.grr_pct,
        customer_churn_rate_pct: ch?.customer_churn_rate_pct ?? null,
        subscription_churn_rate_pct: ch?.subscription_churn_rate_pct ?? null,
      };
    });
  }, [overviewItems, churnItems]);

  const cohortMatrix = useMemo(() => {
    const rows = new Map<
      string,
      { cohort: string; size: number; cells: Record<number, { logo: number | null; nrr: number | null }> }
    >();
    for (const c of cohortQuery.data?.items ?? []) {
      if (!rows.has(c.cohort_year_month)) {
        rows.set(c.cohort_year_month, {
          cohort: c.cohort_year_month,
          size: c.cohort_paying_accounts,
          cells: {},
        });
      }
      const entry = rows.get(c.cohort_year_month)!;
      entry.cells[c.months_since_first_paid] = {
        logo: c.logo_retention_pct,
        nrr: c.cohort_nrr_pct,
      };
    }
    return Array.from(rows.values()).slice(0, 15);
  }, [cohortQuery.data]);

  return (
    <div className="space-y-5">
      <FilterBar
        startDate={startDate}
        endDate={endDate}
        onStartDateChange={setStartDate}
        onEndDateChange={setEndDate}
        onReset={resetDates}
      />

      {churnQuery.data ? (
        <SyntheticNoticeBanner text={churnQuery.data.churn_definition_note} tone="warning" />
      ) : null}

      {error ? (
        <ErrorBanner
          error={error}
          onRetry={() => {
            overviewQuery.refetch();
            churnQuery.refetch();
            cohortQuery.refetch();
          }}
        />
      ) : isLoading ? (
        <LoadingSkeleton cards={4} rows={2} />
      ) : overviewItems.length === 0 ? (
        <EmptyState message="No retention records fall within the selected date range." />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard
              title="Net Revenue Retention (NRR)"
              value={formatPercent(latestRet?.nrr_pct)}
              subtitle={`As of ${latestRet?.year_month} · Opening cohort`}
              accent="cyan"
            />
            <KpiCard
              title="Gross Revenue Retention (GRR)"
              value={formatPercent(latestRet?.grr_pct)}
              subtitle="Excludes expansion (capped ≤100%)"
              accent="blue"
            />
            <KpiCard
              title="Account Logo Churn %"
              value={formatPercent(latestChurn?.customer_churn_rate_pct)}
              subtitle={`${latestChurn?.churned_paying_accounts ?? 0} of ${latestChurn?.opening_paying_accounts ?? 0} opening accounts`}
              badge="Logo Level"
              accent="emerald"
            />
            <KpiCard
              title="Subscription Churn %"
              value={formatPercent(latestChurn?.subscription_churn_rate_pct)}
              subtitle={`${latestChurn?.churned_from_opening_paid_subs ?? 0} of ${latestChurn?.opening_paid_subscriptions ?? 0} opening subs`}
              badge="Sub Level"
              accent="amber"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <ChartCard
              title="NRR vs. GRR Trend"
              subtitle="Evaluated strictly on opening t-1 paying cohort"
            >
              <LineChart data={combinedTrend}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} domain={[85, 135]} tickFormatter={(v) => `${v}%`} />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="nrr_pct" name="NRR %" stroke="#38bdf8" strokeWidth={2} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="grr_pct" name="GRR %" stroke="#818cf8" strokeWidth={2} dot={false} isAnimationActive={false} />
              </LineChart>
            </ChartCard>

            <ChartCard
              title="Account Logo Churn % vs. Subscription Churn %"
              subtitle="Explicit separation prevents multi-subscription churn conflation (DQ-003)"
            >
              <LineChart data={combinedTrend}>
                <CartesianGrid stroke="#1f2b42" strokeDasharray="3 3" />
                <XAxis dataKey="year_month" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} tickFormatter={(v) => `${v}%`} />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  type="monotone"
                  dataKey="customer_churn_rate_pct"
                  name="Account Logo Churn %"
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="subscription_churn_rate_pct"
                  name="Subscription Churn %"
                  stroke="#f59e0b"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ChartCard>
          </div>

          {/* Cohort Retention Matrix */}
          <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4">
            <h3 className="text-sm font-semibold text-slate-100">
              Monthly Customer Cohort Retention Matrix (Cohort NRR % · First-Paid Anchor)
            </h3>
            <p className="mt-0.5 text-xs text-slate-400">
              Anchored on each account&apos;s first paying month so M+0 equals 100.0%.
            </p>
            <div className="mt-3 overflow-x-auto">
              <table className="min-w-full divide-y divide-[#1f2b42] text-xs">
                <thead className="text-left text-[11px] uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">Cohort</th>
                    <th className="py-2 pr-4 text-right">Size</th>
                    {COHORT_OFFSETS.map((m) => (
                      <th key={m} className="px-2 py-2 text-right">
                        M+{m} NRR
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1f2b42]/60 text-slate-200">
                  {cohortMatrix.map((row) => (
                    <tr key={row.cohort}>
                      <td className="py-2 pr-4 font-mono font-medium text-cyan-300">{row.cohort}</td>
                      <td className="py-2 pr-4 text-right tabular-nums">{row.size}</td>
                      {COHORT_OFFSETS.map((m) => {
                        const cell = row.cells[m];
                        const val = cell?.nrr;
                        const bg =
                          val === undefined || val === null
                            ? 'text-slate-600'
                            : val >= 150
                              ? 'bg-cyan-500/20 text-cyan-200'
                              : val >= 100
                                ? 'bg-blue-500/15 text-blue-200'
                                : 'bg-amber-500/15 text-amber-200';
                        return (
                          <td key={m} className={`px-2 py-2 text-right tabular-nums ${bg}`}>
                            {val !== undefined && val !== null ? formatPercent(val, 1) : '—'}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
