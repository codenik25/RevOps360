import React, { useState } from 'react';
import { ShieldAlert } from 'lucide-react';
import { KpiCard } from '../components/cards/KpiCard';
import {
  ErrorBanner,
  LoadingSkeleton,
  SyntheticNoticeBanner,
} from '../components/feedback/StatePanels';
import { FilterBar } from '../components/filters/FilterBar';
import { DataTable, type ColumnDef } from '../components/tables/DataTable';
import { useDataQualityIssues, useDataQualitySummary } from '../hooks/useRevOpsQueries';
import type { DataQualityIssueItem } from '../types/api';
import { formatNumber } from '../utils/formatters';

export const DataQuality: React.FC = () => {
  const [severity, setSeverity] = useState('');
  const [page, setPage] = useState(1);

  const summaryQuery = useDataQualitySummary();
  const issuesQuery = useDataQualityIssues({
    severity: severity || undefined,
    page,
    page_size: 20,
  });

  const error = summaryQuery.error || issuesQuery.error;
  const isLoading = summaryQuery.isLoading || issuesQuery.isLoading;

  const summary = summaryQuery.data;
  const dq = summary?.dq_metrics;

  const columns: ColumnDef<DataQualityIssueItem>[] = [
    {
      key: 'issue_id',
      header: 'Issue ID',
      sortValue: (r) => r.issue_id,
      render: (r) => <span className="font-mono font-semibold text-cyan-300">{r.issue_id}</span>,
    },
    {
      key: 'severity',
      header: 'Severity',
      sortValue: (r) => r.severity,
      render: (r) => {
        const cls =
          r.severity === 'critical'
            ? 'border-rose-500/40 bg-rose-950/60 text-rose-300'
            : r.severity === 'high'
              ? 'border-amber-500/40 bg-amber-950/60 text-amber-300'
              : r.severity === 'medium'
                ? 'border-blue-500/40 bg-blue-950/60 text-blue-300'
                : 'border-slate-600 bg-slate-800 text-slate-300';
        return (
          <span className={`rounded border px-2 py-0.5 text-[10px] font-semibold uppercase ${cls}`}>
            {r.severity}
          </span>
        );
      },
    },
    {
      key: 'affected_count',
      header: 'Affected Count',
      align: 'right',
      sortValue: (r) => r.affected_count,
      render: (r) => formatNumber(r.affected_count),
    },
    {
      key: 'description',
      header: 'Audit Finding & Analytical Consequence',
      render: (r) => <span className="whitespace-normal text-slate-200">{r.description}</span>,
    },
    {
      key: 'remediation',
      header: 'Governance / Remediation',
      render: (r) => <span className="whitespace-normal text-slate-400">{r.remediation}</span>,
    },
  ];

  return (
    <div className="space-y-5">
      <SyntheticNoticeBanner
        tone="warning"
        text="This platform analyzes the public synthetic RavenStack SaaS dataset (2023-01 to 2024-12). Supervised churn classification is explicitly blocked (REJECT_SUPERVISED_CLASSIFIER)."
      />

      <FilterBar
        showDates={false}
        selects={[
          {
            id: 'dq-severity-filter',
            label: 'Issue Severity',
            value: severity,
            onChange: (v) => {
              setSeverity(v);
              setPage(1);
            },
            options: [
              { label: 'All Severities', value: '' },
              { label: 'Critical', value: 'critical' },
              { label: 'High', value: 'high' },
              { label: 'Medium', value: 'medium' },
              { label: 'Low', value: 'low' },
              { label: 'Info', value: 'info' },
            ],
          },
        ]}
        onReset={() => {
          setSeverity('');
          setPage(1);
        }}
      />

      {error ? (
        <ErrorBanner
          error={error}
          onRetry={() => {
            summaryQuery.refetch();
            issuesQuery.refetch();
          }}
        />
      ) : isLoading || !summary || !dq ? (
        <LoadingSkeleton cards={6} rows={2} />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard
              title="Conflicting Churn Accounts"
              value={formatNumber(dq.dq003_conflicting_churn_accounts)}
              subtitle="80.0% conflict across 3 churn flags (DQ-003)"
              accent="rose"
              icon={<ShieldAlert className="h-4 w-4" />}
            />
            <KpiCard
              title="Duplicate Usage IDs"
              value={formatNumber(dq.dq001_colliding_usage_id_rows)}
              subtitle="21 hash collisions; surrogate usage_sk applied"
              accent="amber"
            />
            <KpiCard
              title="Out-of-Window Usage"
              value={formatNumber(dq.dq002_out_of_window_usage_rows)}
              subtitle="77.73% telemetry outside sub dates (preserved)"
              accent="rose"
            />
            <KpiCard
              title="Pre-Signup Tickets"
              value={formatNumber(dq.dq008_tickets_before_signup)}
              subtitle="53.85% submitted before signup_date"
              accent="amber"
            />
            <KpiCard
              title="Null CSAT Scores"
              value={formatNumber(dq.dq005_null_csat_tickets)}
              subtitle="41.25% NULL preserved (DQ-005)"
              accent="blue"
            />
            <KpiCard
              title="Null Churn Feedback"
              value={formatNumber(dq.dq006_null_feedback_churn_events)}
              subtitle="24.67% NULL preserved (DQ-006)"
              accent="blue"
            />
            <KpiCard
              title="Upgrade + Downgrade Conflicts"
              value={formatNumber(dq.dq004_conflicting_upgrade_downgrade_subs)}
              subtitle="Simultaneous raw boolean flags (DQ-004)"
              accent="violet"
            />
            <KpiCard
              title="Pricing / ARR Violations"
              value={formatNumber(dq.dq007_invalid_pricing_or_arr_rows)}
              subtitle="100% verified (ARR = MRR × 12)"
              accent="emerald"
            />
          </div>

          <DataTable
            columns={columns}
            rows={issuesQuery.data?.items ?? []}
            rowKey={(r) => r.issue_id}
            pagination={issuesQuery.data?.pagination}
            onPageChange={setPage}
          />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4">
              <h3 className="text-sm font-semibold text-slate-100">
                Missing / Pending Source Dependencies
              </h3>
              <ul className="mt-2.5 space-y-2 text-xs text-slate-300">
                {summary.pending_sources.map((src) => (
                  <li key={src.source_id} className="rounded border border-[#1f2b42] bg-[#0f1624] p-2.5">
                    <span className="font-mono font-semibold text-amber-300">{src.source_id}</span>{' '}
                    <span className="font-semibold text-slate-100">{src.entity}</span> —{' '}
                    <span className="text-slate-400">{src.status}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-lg border border-[#1f2b42] bg-[#131c2e] p-4">
              <h3 className="text-sm font-semibold text-slate-100">
                Analytical Consequences & Modeling Gate ({summary.churn_modeling_gate})
              </h3>
              <ul className="mt-2.5 space-y-2 text-xs text-slate-300">
                {summary.limitations_summary.map((lim) => (
                  <li key={lim}>• {lim}</li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
